from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session
from typing import Optional
from redis.asyncio import Redis
import logging
import asyncio

from app.db.database import get_db
from app.db.redis_client import get_redis
from app.core.session_handler import get_current_user
from app.utils.cache import cache_get_json, cache_set_json, generate_cache_key, cache_invalidate
from app.utils.performance import PerformanceTimer
from app.utils.logging_utils import log_request, log_success, log_error, log_cache_hit, log_cache_miss, log_warning

from app.modules.portfolio.repository import PortfolioRepository
from app.modules.portfolio.service import PortfolioService
from app.modules.portfolio.schema import (
    PortfolioCreateRequest,
    PortfolioCreateResponse,
    PortfolioUpdateRequest,
    PortfolioUpdateResponse,
    PortfolioDetailResponse,
    PortfolioListResponse,
    MyDataAssetsResponse,
    CreatePortfolioFromMyDataRequest,
)
from app.modules.portfolio.backtest import calculate_portfolio_value, calculate_portfolio_value_async, calculate_asset_values, calculate_asset_values_async
from app.utils.response import success

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Portfolio"])

# 캐시 TTL (초)
PORTFOLIO_CACHE_TTL = 30  # 30초 (포트폴리오는 자주 변경되지 않지만 실시간 가치 계산 필요)
PORTFOLIO_VALUE_CACHE_TTL = 10  # 10초 (가치는 더 자주 변경될 수 있음)


# -----------------------------------------
# Service DI
# -----------------------------------------
def get_portfolio_service(
    db: Session = Depends(get_db),
    redis: Optional[Redis] = Depends(get_redis),
) -> PortfolioService:
    repo = PortfolioRepository(db)
    return PortfolioService(repo=repo, redis=redis)


# -----------------------------------------
# 포트폴리오 목록 조회
# GET /api/v1/portfolios/list
# -----------------------------------------
@router.get(
    "/list",
    response_model=PortfolioListResponse,
)
async def get_portfolio_list(
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    data = await service.get_portfolio_list(
        user_id=current_user["user_id"],
    )
    return success(data)


# -----------------------------------------
# 최신 포트폴리오 조회
# GET /api/v1/portfolios/latest
# -----------------------------------------
@router.get(
    "/latest",
    response_model=PortfolioDetailResponse,
)
async def get_latest_portfolio(
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    data = await service.get_portfolio_detail(
        user_id=current_user["user_id"],
        portfolio_id=None,
    )
    return success(data)


# -----------------------------------------
# 대표 포트폴리오 조회
# GET /api/v1/portfolios/default
# 주의: 이 경로는 /{portfolio_id}보다 먼저 정의되어야 함
# FastAPI가 경로를 매칭할 때 구체적인 경로가 동적 경로보다 우선해야 함
# -----------------------------------------
@router.get(
    "/default",
    name="get_default_portfolio",
    include_in_schema=True,
)
async def get_default_portfolio(
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
    redis: Optional[Redis] = Depends(get_redis),
):
    """대표 포트폴리오 ID 조회 (캐싱 적용)"""
    user_id = current_user["user_id"]
    cache_key = generate_cache_key("portfolio:default", user_id)
    log_request("PortfolioRouter", "GET /default", user_id=user_id)
    
    try:
        # 캐시에서 조회 (Redis가 있는 경우에만)
        if redis:
            try:
                cached_result = await asyncio.wait_for(
                    cache_get_json(redis, cache_key),
                    timeout=2.0
                )
                if cached_result:
                    log_cache_hit("PortfolioRouter", cache_key)
                    return success(cached_result)
            except (asyncio.TimeoutError, Exception) as e:
                log_warning("PortfolioRouter", "Redis 캐시 조회 실패 (무시하고 DB 조회)", error=str(e))
        
        # 캐시에 없으면 DB에서 조회
        portfolio_id = await service.get_default_portfolio_id(user_id=user_id)
        result = {"portfolio_id": portfolio_id}
        
        # 결과를 캐시에 저장 (백그라운드로 처리)
        if redis:
            async def save_to_cache():
                try:
                    await asyncio.wait_for(
                        cache_set_json(redis, cache_key, result, ex=PORTFOLIO_CACHE_TTL),
                        timeout=2.0
                    )
                    logger.debug(f"[PortfolioRouter] 캐시 저장 완료")
                except (asyncio.TimeoutError, Exception) as e:
                    log_warning("PortfolioRouter", "캐시 저장 실패 (무시)", error=str(e))
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(save_to_cache())
            except Exception as e:
                log_warning("PortfolioRouter", "백그라운드 캐시 저장 태스크 생성 실패 (무시)", error=str(e))
        
        log_success("PortfolioRouter", "대표 포트폴리오 조회")
        return success(result)
    except Exception as e:
        log_error("PortfolioRouter", "대표 포트폴리오 조회", e)
        raise


# -----------------------------------------
# 특정 포트폴리오 조회
# GET /api/v1/portfolios/{portfolio_id}
# -----------------------------------------
@router.get(
    "/{portfolio_id}",
    response_model=PortfolioDetailResponse,
)
async def get_portfolio_by_id(
    portfolio_id: int = Path(..., gt=0, description="포트폴리오 ID (양수)"),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
    redis: Optional[Redis] = Depends(get_redis),
):
    """특정 포트폴리오 조회 (캐싱 적용)"""
    user_id = current_user["user_id"]
    cache_key = generate_cache_key("portfolio:detail", user_id, portfolio_id)
    log_request("PortfolioRouter", "GET /{portfolio_id}", user_id=user_id, portfolio_id=portfolio_id)
    
    try:
        # 캐시에서 조회 (Redis가 있는 경우에만)
        if redis:
            try:
                cached_result = await asyncio.wait_for(
                    cache_get_json(redis, cache_key),
                    timeout=2.0
                )
                if cached_result:
                    log_cache_hit("PortfolioRouter", cache_key)
                    return success(cached_result)
            except (asyncio.TimeoutError, Exception) as e:
                log_warning("PortfolioRouter", "Redis 캐시 조회 실패 (무시하고 DB 조회)", error=str(e))
        
        # 캐시에 없으면 DB에서 조회
        data = await service.get_portfolio_detail(
            user_id=user_id,
            portfolio_id=portfolio_id,
        )
        
        # 결과를 캐시에 저장 (백그라운드로 처리)
        if redis:
            async def save_to_cache():
                try:
                    await asyncio.wait_for(
                        cache_set_json(redis, cache_key, data, ex=PORTFOLIO_CACHE_TTL),
                        timeout=2.0
                    )
                    logger.debug(f"[PortfolioRouter] 캐시 저장 완료")
                except (asyncio.TimeoutError, Exception) as e:
                    log_warning("PortfolioRouter", "캐시 저장 실패 (무시)", error=str(e))
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(save_to_cache())
            except Exception as e:
                log_warning("PortfolioRouter", "백그라운드 캐시 저장 태스크 생성 실패 (무시)", error=str(e))
        
        log_success("PortfolioRouter", "포트폴리오 상세 조회")
        return success(data)
    except Exception as e:
        log_error("PortfolioRouter", "포트폴리오 상세 조회", e)
        raise


# -----------------------------------------
# 포트폴리오 생성
# POST /api/v1/portfolios
# -----------------------------------------
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
async def create_portfolio(
    payload: PortfolioCreateRequest,
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
    redis: Optional[Redis] = Depends(get_redis),
):
    """포트폴리오 생성 (캐시 무효화)"""
    user_id = current_user["user_id"]
    result = await service.create_portfolio(
        user_id=user_id,
        payload=payload,
    )
    
    # 사용자 관련 포트폴리오 캐시 무효화 (Redis가 있는 경우에만)
    if redis:
        try:
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:*:{user_id}*"),
                timeout=2.0
            )
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:list:{user_id}"),
                timeout=2.0
            )
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:default:{user_id}"),
                timeout=2.0
            )
        except (asyncio.TimeoutError, Exception) as e:
            log_warning("PortfolioRouter", "캐시 무효화 실패 (무시)", error=str(e))
    
    return success(data=result.model_dump())


# -----------------------------------------
# 포트폴리오 수정
# PATCH /api/v1/portfolios/{portfolio_id}
# -----------------------------------------
@router.patch(
    "/{portfolio_id}",
)
async def update_portfolio(
    portfolio_id: int,
    payload: PortfolioUpdateRequest,
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
    redis: Optional[Redis] = Depends(get_redis),
):
    """포트폴리오 수정 (캐시 무효화)"""
    user_id = current_user["user_id"]
    result = await service.update_portfolio(
        user_id=user_id,
        portfolio_id=portfolio_id,
        payload=payload,
    )
    
    # 해당 포트폴리오 관련 캐시 무효화 (Redis가 있는 경우에만)
    if redis:
        try:
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:detail:{user_id}:{portfolio_id}"),
                timeout=2.0
            )
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:value:{user_id}:{portfolio_id}"),
                timeout=2.0
            )
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:list:{user_id}"),
                timeout=2.0
            )
        except (asyncio.TimeoutError, Exception) as e:
            log_warning("PortfolioRouter", "캐시 무효화 실패 (무시)", error=str(e))
    
    return success(data=result.model_dump())


# -----------------------------------------
# 포트폴리오 삭제
# DELETE /api/v1/portfolios/{portfolio_id}
# -----------------------------------------
@router.delete(
    "/{portfolio_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_portfolio(
    portfolio_id: int = Path(...),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
    redis: Optional[Redis] = Depends(get_redis),
):
    """포트폴리오 삭제 (캐시 무효화)"""
    user_id = current_user["user_id"]
    await service.delete_portfolio(
        user_id=user_id,
        portfolio_id=portfolio_id,
    )
    
    # 해당 포트폴리오 관련 캐시 무효화 (Redis가 있는 경우에만)
    if redis:
        try:
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:*:{user_id}:{portfolio_id}*"),
                timeout=2.0
            )
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:list:{user_id}"),
                timeout=2.0
            )
            await asyncio.wait_for(
                cache_invalidate(redis, f"portfolio:default:{user_id}"),
                timeout=2.0
            )
        except (asyncio.TimeoutError, Exception) as e:
            log_warning("PortfolioRouter", "캐시 무효화 실패 (무시)", error=str(e))


# -----------------------------------------
# 포트폴리오 현재가치
# GET /api/v1/portfolios/{portfolio_id}/value
# -----------------------------------------
@router.get("/{portfolio_id}/value")
async def get_portfolio_value(
    portfolio_id: int = Path(...),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
    redis: Optional[Redis] = Depends(get_redis),
):
    """포트폴리오 현재가치 조회 (캐싱 적용)"""
    user_id = current_user["user_id"]
    cache_key = generate_cache_key("portfolio:value", user_id, portfolio_id)
    log_request("PortfolioRouter", "GET /{portfolio_id}/value", user_id=user_id, portfolio_id=portfolio_id)
    
    try:
        # 캐시에서 조회 (Redis가 있는 경우에만)
        if redis:
            try:
                cached_result = await asyncio.wait_for(
                    cache_get_json(redis, cache_key),
                    timeout=2.0
                )
                if cached_result:
                    log_cache_hit("PortfolioRouter", cache_key)
                    return success(cached_result)
            except (asyncio.TimeoutError, Exception) as e:
                log_warning("PortfolioRouter", "Redis 캐시 조회 실패 (무시하고 계산)", error=str(e))
        
        # 캐시에 없으면 계산
        portfolio_data = await service.get_portfolio_detail(
            user_id=user_id,
            portfolio_id=portfolio_id,
        )
        
        # 현재가치 계산 (비동기 병렬 처리)
        value_result = await calculate_portfolio_value_async(
            assets=portfolio_data.get("assets", [])
        )
        
        # 결과를 캐시에 저장 (백그라운드로 처리)
        if redis:
            async def save_to_cache():
                try:
                    await asyncio.wait_for(
                        cache_set_json(redis, cache_key, value_result, ex=PORTFOLIO_VALUE_CACHE_TTL),
                        timeout=2.0
                    )
                    logger.debug(f"[PortfolioRouter] 캐시 저장 완료")
                except (asyncio.TimeoutError, Exception) as e:
                    log_warning("PortfolioRouter", "캐시 저장 실패 (무시)", error=str(e))
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(save_to_cache())
            except Exception as e:
                log_warning("PortfolioRouter", "백그라운드 캐시 저장 태스크 생성 실패 (무시)", error=str(e))
        
        log_success("PortfolioRouter", "포트폴리오 가치 계산")
        return success(value_result)
    except Exception as e:
        log_error("PortfolioRouter", "포트폴리오 가치 계산", e)
        raise


# -----------------------------------------
# 자산별 현황
# GET /api/v1/portfolios/{portfolio_id}/assets
# -----------------------------------------
@router.get("/{portfolio_id}/assets")
async def get_portfolio_assets(
    portfolio_id: int = Path(...),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    # 포트폴리오 조회
    portfolio_data = await service.get_portfolio_detail(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
    )
    
    # 자산별 현재가치 계산 (비동기 병렬 처리)
    assets_result = await calculate_asset_values_async(
        assets=portfolio_data.get("assets", [])
    )
    
    return success(assets_result)


# -----------------------------------------
# 마이데이터 기반 포트폴리오 생성
# POST /api/v1/portfolios/my-data/create
# 유저당 하나만 생성 가능
# -----------------------------------------
@router.post(
    "/my-data/create",
    status_code=status.HTTP_201_CREATED,
)
async def create_portfolio_from_my_data(
    payload: CreatePortfolioFromMyDataRequest,
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """마이데이터에서 포트폴리오 자동 생성"""
    result = await service.create_portfolio_from_my_data(
        user_id=current_user["user_id"],
        portfolio_name=payload.portfolio_name,
    )
    return success(data=result.model_dump())


# -----------------------------------------
# 대표 포트폴리오 설정
# PUT /api/v1/portfolios/{portfolio_id}/default
# -----------------------------------------
@router.put("/{portfolio_id}/default")
async def set_default_portfolio(
    portfolio_id: int = Path(...),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """대표 포트폴리오 설정"""
    await service.set_default_portfolio(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
    )
    return success({"message": "대표 포트폴리오가 설정되었습니다."})
