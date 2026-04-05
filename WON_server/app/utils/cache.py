"""
Redis 기반 캐싱 유틸리티
"""
import json
import hashlib
from typing import Any, Optional, Callable
from functools import wraps
import logging

logger = logging.getLogger(__name__)


async def cache_get(redis, key: str) -> Optional[str]:
    """캐시에서 데이터 조회"""
    if redis is None:
        return None
    try:
        return await redis.get(key)
    except Exception as e:
        logger.error(f"[Cache] 캐시 조회 실패 (key={key}): {e}")
        return None


async def cache_set(redis, key: str, value: str, ex: int | None = None):
    """캐시에 데이터 저장"""
    if redis is None:
        return
    try:
        await redis.set(key, value, ex=ex)
    except Exception as e:
        logger.error(f"[Cache] 캐시 저장 실패 (key={key}): {e}")


async def cache_get_json(redis, key: str) -> Optional[Any]:
    """캐시에서 JSON 데이터 조회"""
    try:
        value = await cache_get(redis, key)
        if value:
            return json.loads(value)
        return None
    except json.JSONDecodeError as e:
        logger.error(f"[Cache] JSON 파싱 실패 (key={key}): {e}")
        return None
    except Exception as e:
        logger.error(f"[Cache] 캐시 조회 실패 (key={key}): {e}")
        return None


async def cache_set_json(redis, key: str, value: Any, ex: int | None = None):
    """캐시에 JSON 데이터 저장"""
    try:
        json_str = json.dumps(value, ensure_ascii=False, default=str)
        await cache_set(redis, key, json_str, ex=ex)
    except Exception as e:
        logger.error(f"[Cache] 캐시 저장 실패 (key={key}): {e}")


def generate_cache_key(prefix: str, *args, **kwargs) -> str:
    """캐시 키 생성"""
    # args와 kwargs를 문자열로 변환하여 해시 생성
    key_parts = [prefix]
    
    # args 추가
    for arg in args:
        if arg is not None:
            key_parts.append(str(arg))
    
    # kwargs 정렬하여 추가
    if kwargs:
        sorted_kwargs = sorted(kwargs.items())
        for k, v in sorted_kwargs:
            if v is not None:
                key_parts.append(f"{k}:{v}")
    
    # 키가 너무 길면 해시 사용
    key_str = ":".join(key_parts)
    if len(key_str) > 200:
        key_hash = hashlib.md5(key_str.encode()).hexdigest()
        return f"{prefix}:{key_hash}"
    
    return key_str


async def cache_invalidate(redis, pattern: str):
    """패턴에 맞는 캐시 키 삭제"""
    if redis is None:
        return
    try:
        keys = []
        async for key in redis.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            await redis.delete(*keys)
            logger.info(f"[Cache] 캐시 무효화: {len(keys)}개 키 삭제 (pattern={pattern})")
    except Exception as e:
        logger.error(f"[Cache] 캐시 무효화 실패 (pattern={pattern}): {e}")
