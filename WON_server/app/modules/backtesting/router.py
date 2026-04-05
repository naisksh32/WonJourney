import json
import asyncio
from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import StreamingResponse
from redis.asyncio import Redis

from app.core.session_handler import get_current_user
from app.modules.backtesting.service import BacktestingService, get_backtesting_service
from app.db.redis_client import get_redis
from app.utils.response import success

router = APIRouter(tags=["Backtesting"])

# Redis 키 상수
REDIS_KEY_BACKTEST_PROGRESS = "backtest:progress"
REDIS_KEY_BACKTEST_PROGRESS_CHANNEL = "backtest:progress:channel"

# SSE 연결 관리
sse_connections: list[asyncio.Queue] = []


# -----------------------------------------
# 포트폴리오 백테스팅
# GET /api/v1/backtesting/{portfolio_id}
# -----------------------------------------
@router.get("/{portfolio_id}")
async def get_portfolio_backtest(
    portfolio_id: int = Path(...),
    days: int = Query(default=365, ge=30, le=2555, description="백테스팅 기간 (일), 최대 7년"),
    rebalancing_period: str = Query(default="none", description="리밸런싱 주기 (none, monthly, quarterly, yearly)"),
    current_user: dict = Depends(get_current_user),
    service: BacktestingService = Depends(get_backtesting_service),
    redis: Redis = Depends(get_redis),
):
    """포트폴리오 백테스팅 결과 조회"""
    
    # 진행률 콜백 함수
    async def progress_callback(current: int, total: int):
        """진행률 업데이트 및 브로드캐스트"""
        message = json.dumps({
            "type": "progress",
            "current": current,
            "total": total,
            "is_loading": current < total
        })
        
        # Redis에 저장 및 Pub/Sub 브로드캐스트
        try:
            await redis.setex(
                REDIS_KEY_BACKTEST_PROGRESS,
                5 * 60,  # 5분 TTL
                message
            )
            await redis.publish(REDIS_KEY_BACKTEST_PROGRESS_CHANNEL, message)
        except Exception:
            pass
        
        # SSE 연결된 클라이언트들에게도 전송
        disconnected = []
        for queue in sse_connections:
            try:
                await queue.put(f"data: {message}\n\n")
            except Exception:
                disconnected.append(queue)
        
        for queue in disconnected:
            if queue in sse_connections:
                sse_connections.remove(queue)
    
    result = await service.get_portfolio_backtest(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
        days=days,
        rebalancing_period=rebalancing_period,
        progress_callback=progress_callback,
    )
    
    return success(result)


# -----------------------------------------
# 포트폴리오 예측 (머신러닝)
# POST /api/v1/backtesting/{portfolio_id}/predict
# -----------------------------------------
@router.post("/{portfolio_id}/predict")
async def get_portfolio_prediction(
    portfolio_id: int = Path(...),
    days: int = Query(default=365, ge=30, le=730, description="예측 기간 (일), 최대 2년"),
    backtest_days: int = Query(default=365, ge=30, le=2555, description="백테스팅 기간 (일), 예측에 사용할 데이터 기간"),
    arima_p: int = Query(default=2, ge=0, le=5, description="ARIMA AR 차수 (p)"),
    arima_d: int = Query(default=1, ge=0, le=2, description="ARIMA 차분 차수 (d)"),
    arima_q: int = Query(default=2, ge=0, le=5, description="ARIMA MA 차수 (q)"),
    current_user: dict = Depends(get_current_user),
    service: BacktestingService = Depends(get_backtesting_service),
    redis: Redis = Depends(get_redis),
):
    """포트폴리오 머신러닝 예측 결과 조회"""
    
    result = await service.get_portfolio_prediction(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
        prediction_days=days,
        backtest_days=backtest_days,
        arima_p=arima_p,
        arima_d=arima_d,
        arima_q=arima_q,
    )
    
    return success(result)


@router.get("/progress/stream")
async def stream_backtest_progress(redis: Redis = Depends(get_redis)):
    """백테스팅 진행률 SSE 스트리밍"""
    async def event_generator():
        queue = asyncio.Queue()
        sse_connections.append(queue)
        pubsub = None
        
        try:
            # Redis에서 초기 진행률 조회
            initial_data = {
                "type": "progress",
                "current": 0,
                "total": 10,
                "is_loading": False
            }
            
            try:
                cached_progress = await redis.get(REDIS_KEY_BACKTEST_PROGRESS)
                if cached_progress:
                    cached = json.loads(cached_progress)
                    initial_data = {
                        "type": "progress",
                        "current": cached.get("current", 0),
                        "total": cached.get("total", 10),
                        "is_loading": cached.get("is_loading", False)
                    }
            except Exception:
                pass
            
            yield f"data: {json.dumps(initial_data)}\n\n"
            
            # Redis Pub/Sub 구독 시작
            try:
                pubsub = redis.pubsub()
                await pubsub.subscribe(REDIS_KEY_BACKTEST_PROGRESS_CHANNEL)
            except Exception:
                pubsub = None
            
            # 연결 유지 및 메시지 전송
            while True:
                try:
                    # Redis Pub/Sub에서 메시지 수신
                    if pubsub:
                        try:
                            message = await asyncio.wait_for(
                                pubsub.get_message(timeout=1.0),
                                timeout=1.0
                            )
                            if message and message.get('type') == 'message':
                                data = json.loads(message['data'])
                                yield f"data: {json.dumps(data)}\n\n"
                                continue
                        except asyncio.TimeoutError:
                            pass
                        except Exception:
                            pass
                    
                    # 메모리 큐에서 메시지 가져오기
                    try:
                        message = await asyncio.wait_for(queue.get(), timeout=30.0)
                        yield message
                    except asyncio.TimeoutError:
                        yield ": keepalive\n\n"
                        
                except Exception:
                    break
        finally:
            if queue in sse_connections:
                sse_connections.remove(queue)
            if pubsub:
                try:
                    await pubsub.unsubscribe(REDIS_KEY_BACKTEST_PROGRESS_CHANNEL)
                    await pubsub.close()
                except Exception:
                    pass
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
