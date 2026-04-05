from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
from redis.asyncio import Redis
from app.utils.response import success
from app.db.database import get_db, SessionLocal
from app.db.redis_client import get_redis
from app.core.session_handler import get_current_user
from app.utils.cache import cache_get_json, cache_set_json, generate_cache_key
from app.utils.performance import PerformanceTimer
from app.utils.logging_utils import log_request, log_success, log_error, log_cache_hit, log_cache_miss, log_warning
from .service import Service
from .schema import NewsListResponse
from app.modules.auth.model import User
from app.modules.users.model import UserInterest
import logging
import asyncio

logger = logging.getLogger(__name__)

router = APIRouter(tags=["News"])

# 캐시 TTL (초)
NEWS_CACHE_TTL = 300  # 5분
OLDER_NEWS_CACHE_TTL = 600  # 10분 (이전 뉴스는 더 오래 캐싱)

# 백그라운드 작업 상태
news_background_task = None
NEWS_REFRESH_INTERVAL = 5 * 60  # 5분마다 갱신


@router.get("/")
async def get_curated_news(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Optional[Redis] = Depends(get_redis),
    limit: Optional[int] = None,  # limit 제거 (모든 뉴스 조회)
):
    """
    사용자의 관심 산업에 맞는 뉴스 기사를 조회합니다. (캐싱 적용)
    
    - user_interests 테이블에서 사용자의 theme_keyword ID 조회
    - themes 테이블에서 해당 keyword 값 조회
    - news 테이블에서 industry 필드가 keyword들과 일치하는 뉴스 조회
    """
    import asyncio
    from app.utils.performance import PerformanceTimer
    from app.utils.logging_utils import log_request, log_success, log_error, log_cache_hit, log_cache_miss, log_warning
    
    user_id = current_user["user_id"]
    timer = PerformanceTimer("관심 산업별 뉴스 조회")
    log_request("NewsRouter", "GET /", user_id=user_id, limit=limit)
    
    # 캐시 키 생성
    cache_key = generate_cache_key("news:curated", user_id, limit)
    
    try:
        # 캐시에서 조회 (Redis가 있는 경우에만)
        if redis:
            timer.start("Redis 캐시 조회")
            try:
                cached_result = await asyncio.wait_for(
                    cache_get_json(redis, cache_key),
                    timeout=2.0
                )
                timer.end("Redis 캐시 조회")
                if cached_result:
                    timer.log_summary()
                    log_cache_hit("NewsRouter", cache_key, timer.stages.get("Redis 캐시 조회", 0))
                    return success(cached_result)
            except asyncio.TimeoutError:
                timer.end("Redis 캐시 조회")
                log_warning("NewsRouter", "Redis 캐시 조회 타임아웃 (2초), DB에서 직접 조회")
            except Exception as redis_error:
                timer.end("Redis 캐시 조회")
                log_warning("NewsRouter", "Redis 캐시 조회 실패 (무시하고 DB 조회)", error=str(redis_error))
        else:
            log_cache_miss("NewsRouter", "Redis가 없어 DB에서 직접 조회")
        
        # 캐시에 없으면 DB에서 조회
        timer.start("DB 조회")
        service = Service(db)
        # limit이 None이거나 0이면 모든 뉴스 조회 (이전 일자 포함)
        result = service.get_curated_news_by_interests(
            user_id=user_id,
            limit=None if not limit or limit <= 0 else limit,
        )
        timer.end("DB 조회")
        
        # 결과를 캐시에 저장 (백그라운드로 처리)
        result_dict = result.model_dump()
        if redis:
            async def save_to_cache():
                try:
                    await asyncio.wait_for(
                        cache_set_json(redis, cache_key, result_dict, ex=NEWS_CACHE_TTL),
                        timeout=2.0
                    )
                    logger.debug(f"[NewsRouter] 캐시 저장 완료")
                except (asyncio.TimeoutError, Exception) as e:
                    log_warning("NewsRouter", "캐시 저장 실패 (무시)", error=str(e))
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(save_to_cache())
            except Exception as e:
                log_warning("NewsRouter", "백그라운드 캐시 저장 태스크 생성 실패 (무시)", error=str(e))
        
        timer.log_summary(threshold_seconds=10.0)
        log_success("NewsRouter", "관심 산업별 뉴스 조회", result_count=result.total)
        return success(result_dict)
    except Exception as e:
        timer.log_summary()
        log_error("NewsRouter", "관심 산업별 뉴스 조회", e)
        # 에러 발생 시에도 빈 응답 반환 (프론트엔드 크래시 방지)
        from app.modules.news.schema import NewsListResponse
        empty_result = NewsListResponse(news=[], total=0, user_interests=[])
        return success(empty_result.model_dump())


@router.post("/click")
async def log_news_click():
    return success({"message": "logged"})


@router.get("/search")
async def search_news_by_keyword(
    keyword: str,
    db: Session = Depends(get_db),
    limit: int = 10,
    days: Optional[int] = None,
):
    """
    키워드(기업명)로 뉴스를 검색합니다.
    news_sentiment 테이블에서 company_name으로 먼저 조회하고,
    결과가 없으면 news.keyword로 fallback 검색합니다.
    MCP 서버에서 사용하는 공개 API입니다.
    
    Args:
        keyword: 검색할 키워드/기업명 (예: "삼성전자")
        limit: 반환할 최대 뉴스 개수 (기본값: 10)
        days: 최근 N일 이내 뉴스만 조회 (선택)
    """
    from app.utils.logging_utils import log_request, log_success, log_error
    log_request("NewsRouter", "GET /search", keyword=keyword, limit=limit, days=days)
    
    try:
        service = Service(db)
        # news_sentiment로 먼저 검색, 결과가 없으면 news.keyword로 fallback
        result = service.search_news_by_keyword_with_fallback(
            keyword=keyword,
            limit=limit if limit > 0 else None,
            days=days
        )
        log_success("NewsRouter", "뉴스 검색", result_count=result.total)
        return success(result.model_dump())
    except Exception as e:
        log_error("NewsRouter", "뉴스 검색", e)
        raise


@router.get("/latest")
async def get_latest_news(
    db: Session = Depends(get_db),
    limit: int = 10,
    keyword: Optional[str] = None,
):
    """
    최신 뉴스를 조회합니다.
    MCP 서버에서 사용하는 공개 API입니다.
    
    Args:
        limit: 반환할 최대 뉴스 개수 (기본값: 10)
        keyword: 필터링할 키워드/기업명 (선택)
    """
    from app.utils.logging_utils import log_request, log_success, log_error
    log_request("NewsRouter", "GET /latest", limit=limit, keyword=keyword)
    
    try:
        service = Service(db)
        result = service.get_latest_news(
            limit=limit if limit > 0 else None,
            keyword=keyword
        )
        log_success("NewsRouter", "최신 뉴스 조회", result_count=result.total)
        return success(result.model_dump())
    except Exception as e:
        log_error("NewsRouter", "최신 뉴스 조회", e)
        raise


@router.get("/older")
async def get_older_news(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Optional[Redis] = Depends(get_redis),
    before_date: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
):
    """
    이전 뉴스들을 조회합니다 (페이지네이션 지원, 캐싱 적용).
    
    Args:
        before_date: 이 날짜 이전의 뉴스만 조회 (YYYY-MM-DD 형식, 선택)
        limit: 반환할 최대 뉴스 개수 (기본값: 50)
        offset: 건너뛸 뉴스 개수 (페이지네이션용, 기본값: 0)
    """
    from app.utils.performance import PerformanceTimer
    from app.utils.logging_utils import log_cache_hit, log_cache_miss, log_warning
    
    timer = PerformanceTimer("이전 뉴스 조회")
    log_request("NewsRouter", "GET /older", before_date=before_date, limit=limit, offset=offset)
    
    # 캐시 키 생성
    cache_key = generate_cache_key("news:older", before_date, limit, offset)
    
    try:
        # 캐시에서 조회 (Redis가 있는 경우에만)
        if redis:
            timer.start("Redis 캐시 조회")
            try:
                cached_result = await asyncio.wait_for(
                    cache_get_json(redis, cache_key),
                    timeout=2.0
                )
                timer.end("Redis 캐시 조회")
                if cached_result:
                    timer.log_summary()
                    log_cache_hit("NewsRouter", cache_key)
                    return success(cached_result)
            except (asyncio.TimeoutError, Exception) as e:
                timer.end("Redis 캐시 조회")
                log_warning("NewsRouter", "Redis 캐시 조회 실패 (무시하고 DB 조회)", error=str(e))
        else:
            log_cache_miss("NewsRouter", "Redis가 없어 DB에서 직접 조회")
        
        # 캐시에 없으면 DB에서 조회
        timer.start("DB 조회")
        service = Service(db)
        result = service.get_older_news(
            before_date=before_date,
            limit=limit if limit > 0 else None,
            offset=offset if offset >= 0 else 0,
        )
        timer.end("DB 조회")
        
        # 결과를 캐시에 저장 (백그라운드로 처리)
        result_dict = result.model_dump()
        if redis:
            async def save_to_cache():
                try:
                    await asyncio.wait_for(
                        cache_set_json(redis, cache_key, result_dict, ex=OLDER_NEWS_CACHE_TTL),
                        timeout=2.0
                    )
                    logger.debug(f"[NewsRouter] 캐시 저장 완료")
                except (asyncio.TimeoutError, Exception) as e:
                    log_warning("NewsRouter", "캐시 저장 실패 (무시)", error=str(e))
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(save_to_cache())
            except Exception as e:
                log_warning("NewsRouter", "백그라운드 캐시 저장 태스크 생성 실패 (무시)", error=str(e))
        
        timer.log_summary()
        log_success("NewsRouter", "이전 뉴스 조회", result_count=result.total)
        return success(result_dict)
    except Exception as e:
        timer.log_summary()
        log_error("NewsRouter", "이전 뉴스 조회", e)
        raise


async def preload_news_for_user(user_id: int, redis: Optional[Redis] = None, semaphore: Optional[asyncio.Semaphore] = None):
    """
    특정 사용자의 뉴스 데이터를 미리 로드하고 Redis에 캐싱합니다.
    """
    # Semaphore로 동시 실행 수 제한
    if semaphore:
        async with semaphore:
            await _preload_news_for_user_internal(user_id, redis)
    else:
        await _preload_news_for_user_internal(user_id, redis)


async def _preload_news_for_user_internal(user_id: int, redis: Optional[Redis] = None):
    """
    실제 뉴스 로드 로직 (내부 함수)
    """
    db = SessionLocal()
    try:
        service = Service(db)
        result = service.get_curated_news_by_interests(user_id=user_id, limit=None)
        
        # Redis에 캐싱
        if redis:
            cache_key = generate_cache_key("news:curated", user_id, None)
            result_dict = result.model_dump()
            await cache_set_json(redis, cache_key, result_dict, ex=NEWS_CACHE_TTL)
            logger.info(f"[NewsBackground] ✅ 사용자 {user_id} 뉴스 캐싱 완료: {result.total}개")
        else:
            logger.warning(f"[NewsBackground] ⚠️ Redis가 없어 사용자 {user_id} 뉴스 캐싱 스킵")
    except Exception as e:
        logger.error(f"[NewsBackground] ❌ 사용자 {user_id} 뉴스 로드 실패: {e}")
    finally:
        db.close()


async def start_news_background_preload(redis: Optional[Redis] = None):
    """
    서버 시작 시 및 주기적으로 모든 사용자의 뉴스 데이터를 미리 로드합니다.
    """
    # 서버 시작 후 30초 대기 (다른 초기화 작업 완료 대기)
    await asyncio.sleep(30)
    
    logger.info("[NewsBackground] 📰 뉴스 백그라운드 프리로드 시작...")
    
    # 동시 실행 수 제한 (DB 연결 풀 보호)
    MAX_CONCURRENT_PRELOADS = 5  # 최대 5개 동시 실행
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_PRELOADS)
    
    while True:
        try:
            db = SessionLocal()
            try:
                # 관심 산업이 있는 사용자만 조회
                users_with_interests = (
                    db.query(User.id)
                    .join(UserInterest, User.id == UserInterest.user_id)
                    .filter(User.deleted_at.is_(None))
                    .distinct()
                    .all()
                )
                user_ids = [user[0] for user in users_with_interests]
                
                logger.info(f"[NewsBackground] 관심 산업이 있는 사용자 수: {len(user_ids)}명")
                
                if user_ids:
                    # 배치로 나누어 처리 (한 번에 너무 많이 실행하지 않도록)
                    BATCH_SIZE = 20
                    for i in range(0, len(user_ids), BATCH_SIZE):
                        batch = user_ids[i:i + BATCH_SIZE]
                        logger.info(f"[NewsBackground] 배치 {i//BATCH_SIZE + 1} 처리 중: {len(batch)}명")
                        
                        # 배치 내에서 병렬로 로드 (Semaphore로 동시 실행 수 제한)
                        tasks = [preload_news_for_user(user_id, redis, semaphore) for user_id in batch]
                        await asyncio.gather(*tasks, return_exceptions=True)
                        
                        # 배치 간 짧은 대기 (DB 부하 분산)
                        if i + BATCH_SIZE < len(user_ids):
                            await asyncio.sleep(2)
                    
                    logger.info(f"[NewsBackground] ✅ 모든 사용자 뉴스 프리로드 완료")
                else:
                    logger.info(f"[NewsBackground] 관심 산업이 있는 사용자가 없습니다.")
                    
            finally:
                db.close()
            
            # 5분마다 갱신
            await asyncio.sleep(NEWS_REFRESH_INTERVAL)
        except Exception as e:
            # DB 연결 실패 등 오류 발생 시에도 백그라운드 작업 계속 실행
            from app.utils.logging_utils import log_error
            log_error("NewsBackground", "뉴스 프리로드 오류", e)
            logger.warning(f"[NewsBackground] ⚠️ 오류 발생, 1분 후 재시도: {str(e)}")
            await asyncio.sleep(60)  # 1분 후 재시도


async def start_news_background():
    """서버 시작 시 호출 - 백그라운드에서 뉴스 데이터 프리로드 시작"""
    global news_background_task
    logger.info("🚀 News 모듈: 백그라운드 뉴스 프리로드 시작...")
    
    try:
        # Redis 연결 가져오기
        redis = None
        try:
            from app.db.redis_client import get_redis
            redis_gen = get_redis()
            redis = await redis_gen.__anext__()
        except Exception as e:
            logger.warning(f"⚠️ News: Redis 연결 실패 (프리로드 스킵): {e}")
        
        # 백그라운드 태스크 시작 (예외가 발생해도 서버는 계속 실행)
        news_background_task = asyncio.create_task(start_news_background_preload(redis=redis))
        logger.info("✅ News 모듈: 백그라운드 태스크 시작 완료 (5분마다 갱신)")
    except Exception as e:
        logger.error(f"[NewsBackground] ❌ 백그라운드 태스크 생성 실패 (서버는 계속 실행): {e}")
        logger.exception(f"[NewsBackground] 전체 스택 트레이스:")


async def shutdown_news_background():
    """서버 종료 시 호출"""
    global news_background_task
    if news_background_task:
        news_background_task.cancel()
        try:
            await news_background_task
        except asyncio.CancelledError:
            pass
        logger.info("✅ News 모듈: 백그라운드 태스크 종료 완료")