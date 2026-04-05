from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from redis.asyncio import Redis
import logging

from app.db.database import get_db
from app.db.redis_client import get_redis
from app.core.session_handler import get_current_user
from app.utils.response import success, raise_app_error
from app.utils.cache import cache_invalidate, cache_get_json, cache_set_json
from .service import UserService
from .schema import (
    ThemeResponse,
    UserInterestRequest,
    UserInterestResponse,
    UserInfoResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Users"])


@router.get("/me")
async def get_me(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """현재 사용자 정보 및 관심 산업 선택 여부 조회"""
    service = UserService(db)
    user_info = service.get_user_info(current_user["user_id"])
    return success(user_info)


@router.get("/themes")
async def get_themes(db: Session = Depends(get_db)):
    """모든 테마(관심 산업) 조회"""
    from app.utils.logging_utils import log_request, log_success, log_error
    
    log_request("UsersRouter", "GET /themes")
    try:
        service = UserService(db)
        themes = service.get_all_themes()
        log_success("UsersRouter", "테마 조회", result_count=len(themes))
        return success(themes)
    except Exception as e:
        log_error("UsersRouter", "테마 조회", e)
        raise


@router.get("/interests")
async def get_interests(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Optional[Redis] = Depends(get_redis),
):
    """현재 사용자의 관심 산업 조회 (캐싱 적용)"""
    import asyncio
    from app.utils.performance import PerformanceTimer
    from app.utils.logging_utils import log_request, log_success, log_error, log_cache_hit, log_cache_miss, log_warning
    
    user_id = current_user["user_id"]
    timer = PerformanceTimer("관심 산업 조회")
    log_request("UsersRouter", "GET /interests", user_id=user_id)
    
    # 캐시 키 생성
    cache_key = f"user:interests:{user_id}"
    
    async def _fetch_interests():
        try:
            # Redis 캐시에서 조회 (타임아웃 2초로 제한, Redis가 있는 경우에만)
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
                        log_cache_hit("UsersRouter", cache_key, timer.stages.get("Redis 캐시 조회", 0))
                        return cached_result
                except asyncio.TimeoutError:
                    timer.end("Redis 캐시 조회")
                    log_warning("UsersRouter", "Redis 캐시 조회 타임아웃 (2초), DB에서 직접 조회")
                except Exception as redis_error:
                    timer.end("Redis 캐시 조회")
                    log_warning("UsersRouter", "Redis 캐시 조회 실패 (무시하고 DB 조회)", error=str(redis_error))
            else:
                log_cache_miss("UsersRouter", "Redis가 없어 DB에서 직접 조회")
            
            # 캐시에 없거나 Redis 오류 시 DB에서 조회
            timer.start("DB 조회")
            service = UserService(db)
            interests = service.get_user_interests(user_id)
            timer.end("DB 조회")
            
            # 결과를 캐시에 저장 (5분 TTL) - 백그라운드로 처리 (응답 지연 최소화)
            interests_list = [
                {
                    "id": interest["id"],
                    "user_id": interest["user_id"],
                    "theme_keyword": interest["theme_keyword"],
                    "created_at": interest["created_at"],
                }
                for interest in interests
            ]
            
            # Redis 캐시 저장은 백그라운드로 처리 (응답을 기다리지 않음, Redis가 있는 경우에만)
            if redis:
                async def save_to_cache():
                    try:
                        await asyncio.wait_for(
                            cache_set_json(redis, cache_key, interests_list, ex=300),
                            timeout=2.0
                        )
                        logger.debug(f"[UsersRouter] 캐시 저장 완료")
                    except (asyncio.TimeoutError, Exception) as e:
                        log_warning("UsersRouter", "캐시 저장 실패 (무시)", error=str(e))
                
                try:
                    loop = asyncio.get_event_loop()
                    loop.create_task(save_to_cache())
                except Exception as e:
                    log_warning("UsersRouter", "백그라운드 캐시 저장 태스크 생성 실패 (무시)", error=str(e))
            
            timer.log_summary()
            log_success("UsersRouter", "관심 산업 조회", result_count=len(interests_list))
            return interests_list
        except Exception as e:
            timer.log_summary()
            log_error("UsersRouter", "관심 산업 조회", e)
            raise
    
    try:
        # 전체 엔드포인트에 5초 타임아웃 적용
        result = await asyncio.wait_for(_fetch_interests(), timeout=5.0)
        return success(result)
    except asyncio.TimeoutError:
        log_error("UsersRouter", "관심 산업 조회 타임아웃 (5초 초과)", Exception("Request timeout"))
        from app.utils.response import raise_app_error
        raise_app_error("TIMEOUT", description="요청 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.")
    except Exception as e:
        log_error("UsersRouter", "관심 산업 조회", e)
        raise


@router.post("/interests")
async def save_interests(
    request: UserInterestRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """사용자 관심 산업 저장/수정"""
    import asyncio
    from app.utils.performance import PerformanceTimer
    from app.utils.logging_utils import log_request, log_success, log_error, log_warning
    
    if not request.theme_ids:
        raise_app_error("USER-400", description="최소 1개 이상의 관심 산업을 선택해주세요.")

    user_id = current_user["user_id"]
    timer = PerformanceTimer("관심 산업 저장")
    log_request("UsersRouter", "POST /interests", user_id=user_id, theme_count=len(request.theme_ids))
    
    try:
        # 관심 산업 저장
        timer.start("DB 저장")
        service = UserService(db)
        result = service.save_user_interests(user_id, request.theme_ids)
        timer.end("DB 저장")
        
        # 관심 산업 조회 캐시 무효화
        if redis:
            timer.start("캐시 무효화")
            try:
                interests_cache_key = f"user:interests:{user_id}"
                await redis.delete(interests_cache_key)
                logger.debug(f"[UsersRouter] 관심 산업 조회 캐시 무효화 완료")
            except Exception as e:
                log_warning("UsersRouter", "관심 산업 조회 캐시 무효화 실패 (무시)", error=str(e))
            timer.end("캐시 무효화")
        
        # 메모리 캐시 업데이트 (빠르게 처리)
        timer.start("메모리 캐시 업데이트")
        try:
            from app.modules.news.service import _update_cached_user_interests
            _update_cached_user_interests(user_id, result, db)
            logger.debug(f"[UsersRouter] 메모리 캐시 업데이트 완료")
        except Exception as e:
            log_warning("UsersRouter", "메모리 캐시 업데이트 실패 (무시)", error=str(e))
        timer.end("메모리 캐시 업데이트")
        
        # Redis 캐시 무효화는 백그라운드에서 처리 (응답 지연 최소화)
        if redis:
            async def invalidate_redis_cache():
                try:
                    await cache_invalidate(redis, f"news:curated:{user_id}*")
                    logger.debug(f"[UsersRouter] 백그라운드 Redis 캐시 무효화 완료")
                except Exception as e:
                    log_warning("UsersRouter", "백그라운드 Redis 캐시 무효화 실패 (무시)", error=str(e))
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(invalidate_redis_cache())
            except Exception as e:
                log_warning("UsersRouter", "백그라운드 태스크 생성 실패 (무시)", error=str(e))
        
        timer.log_summary(threshold_seconds=2.0)
        log_success("UsersRouter", "관심 산업 저장", result_count=len(result))
        return success(result)
    except Exception as e:
        timer.log_summary()
        log_error("UsersRouter", "관심 산업 저장", e)
        raise


@router.delete("/interests")
async def delete_interests(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """사용자 관심 산업 삭제"""
    from app.utils.performance import measure_time
    from app.utils.logging_utils import log_request, log_success, log_warning
    
    user_id = current_user["user_id"]
    log_request("UsersRouter", "DELETE /interests", user_id=user_id)
    
    with measure_time("관심 산업 삭제", threshold_seconds=1.0):
        service = UserService(db)
        service.repo.delete_user_interests(user_id)
    
    # 관심 산업 조회 캐시 무효화
    if redis:
        try:
            interests_cache_key = f"user:interests:{user_id}"
            await redis.delete(interests_cache_key)
            logger.debug(f"[UsersRouter] 관심 산업 조회 캐시 무효화 완료")
        except Exception as e:
            log_warning("UsersRouter", "관심 산업 조회 캐시 무효화 실패 (무시)", error=str(e))
    
    # 뉴스 서비스의 사용자 관심 산업 캐시 무효화
    try:
        from app.modules.news.service import _invalidate_user_interests_cache
        _invalidate_user_interests_cache(user_id)
        logger.debug(f"[UsersRouter] 사용자 관심 산업 캐시 무효화: user_id={user_id}")
    except Exception as e:
        log_warning("UsersRouter", "캐시 무효화 실패 (무시)", error=str(e))
    
    # 뉴스 관련 Redis 캐시 무효화
    if redis:
        try:
            await cache_invalidate(redis, f"news:curated:{user_id}*")
            logger.debug(f"[UsersRouter] 뉴스 캐시 무효화 완료: user_id={user_id}")
        except Exception as e:
            log_warning("UsersRouter", "뉴스 캐시 무효화 실패 (무시)", error=str(e))
    
    log_success("UsersRouter", "관심 산업 삭제")
    return success({"message": "관심 산업이 삭제되었습니다."})


@router.patch("/me/withdraw")
async def withdraw_user(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """회원 탈퇴"""
    # TODO: 회원 탈퇴 로직 구현
    return success({"message": "withdraw success"})
