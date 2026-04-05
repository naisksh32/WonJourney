import json
from typing import Any, Optional

# NOTE: Redis DI는 service에서 의존성 주입으로 연결할 예정
class BacktestingRepository:
    def __init__(self, redis: Any | None = None):
        # TODO: 실제 구현 시 Depends(get_redis)로 주입하거나 setter 제공
        self.redis = redis

    async def get_cached_series(self, portfolio_id: str, window: str) -> Optional[dict]:
        """
        Redis 캐시 조회
        """
        # TODO:
        # key = f"bt:{portfolio_id}:{window}"
        # raw = await self.redis.get(key)
        # return json.loads(raw) if raw else None
        return None  # 임시

    async def save_series(self, portfolio_id: str, window: str, payload: dict, ttl_sec: int = 300) -> None:
        """
        Redis 캐시 저장
        """
        # TODO:
        # key = f"bt:{portfolio_id}:{window}"
        # await self.redis.setex(key, ttl_sec, json.dumps(payload))
        return None
