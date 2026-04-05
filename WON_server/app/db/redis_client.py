from redis.asyncio import from_url, Redis
from app.core.config import settings
import logging
import asyncio
from typing import Optional

logger = logging.getLogger(__name__)

# 전역 Redis 연결 풀 (재사용)
_redis_client: Optional[Redis] = None
_redis_lock = asyncio.Lock()


async def _create_redis_client() -> Optional[Redis]:
    """Redis 클라이언트 생성 (재연결 로직 포함)"""
    try:
        client = await asyncio.wait_for(
            from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=3.0,  # 연결 타임아웃 3초로 증가
                socket_timeout=10.0,  # 소켓 타임아웃 10초로 증가
                retry_on_timeout=True,
                health_check_interval=30,
                # 연결 풀 설정
                max_connections=50,  # 최대 연결 수
                retry_on_error=[ConnectionError, TimeoutError],
            ),
            timeout=5.0  # 전체 연결 타임아웃 5초로 증가
        )
        # 연결 테스트 (2초 타임아웃)
        await asyncio.wait_for(client.ping(), timeout=2.0)
        logger.info(f"[Redis] 연결 성공: {settings.redis_url}")
        return client
    except (asyncio.TimeoutError, Exception) as e:
        logger.warning(f"[Redis] 연결 실패 또는 타임아웃: {e}")
        return None


async def get_redis():
    """
    Redis 클라이언트 의존성 (FastAPI Depends용)
    - 전역 연결 풀 재사용
    - 자동 재연결 지원
    """
    global _redis_client
    
    # 이미 연결이 있고 살아있는지 확인
    if _redis_client is not None:
        try:
            await asyncio.wait_for(_redis_client.ping(), timeout=1.0)
            yield _redis_client
            return
        except Exception as e:
            logger.warning(f"[Redis] 기존 연결 확인 실패, 재연결 시도: {e}")
            # 기존 연결이 끊어졌으면 닫고 재연결
            try:
                await _redis_client.close()
            except:
                pass
            _redis_client = None
    
    # 새 연결 생성 (락으로 동시성 제어)
    async with _redis_lock:
        # 락을 획득한 후 다시 확인 (다른 요청이 이미 연결했을 수 있음)
        if _redis_client is not None:
            try:
                await asyncio.wait_for(_redis_client.ping(), timeout=1.0)
                yield _redis_client
                return
            except:
                _redis_client = None
        
        # 새 연결 생성
        _redis_client = await _create_redis_client()
        
        if _redis_client is None:
            # 연결 실패 시 None 반환 (graceful degradation)
            yield None
        else:
            yield _redis_client


async def close_redis():
    """애플리케이션 종료 시 Redis 연결 종료"""
    global _redis_client
    if _redis_client:
        try:
            await _redis_client.close()
            logger.info("[Redis] 연결 종료")
        except Exception as e:
            logger.warning(f"[Redis] 연결 종료 실패: {e}")
        finally:
            _redis_client = None
