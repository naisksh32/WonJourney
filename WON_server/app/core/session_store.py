# app/core/session_store.py
"""
Redis 기반 세션 스토어
- 세션 ID를 키로, 사용자 정보를 값으로 저장
- TTL을 설정하여 자동 만료 처리
"""
import json
import uuid
from datetime import timedelta
from typing import Optional, Dict, Any
from redis.asyncio import Redis

from app.core.config import settings


class SessionStore:
    """Redis 기반 세션 관리"""
    
    # 세션 TTL (7일)
    SESSION_TTL = timedelta(days=7)
    
    def __init__(self, redis_client: Optional[Redis]):
        self.redis = redis_client
    
    def _get_session_key(self, session_id: str) -> str:
        """세션 키 생성"""
        return f"session:{session_id}"
    
    async def create_session(
        self, 
        user_id: int, 
        nickname: str,
        provider: str = "kakao"
    ) -> str:
        """
        새로운 세션 생성
        
        Args:
            user_id: 사용자 ID
            nickname: 사용자 닉네임
            provider: OAuth 제공자
            
        Returns:
            session_id: 생성된 세션 ID
        """
        session_id = str(uuid.uuid4())
        session_data = {
            "user_id": user_id,
            "nickname": nickname,
            "provider": provider,
        }
        
        if self.redis is None:
            # Redis가 없으면 세션 ID만 반환 (메모리 기반 세션 사용 불가)
            return session_id
        
        key = self._get_session_key(session_id)
        try:
            await self.redis.setex(
                key,
                int(self.SESSION_TTL.total_seconds()),
                json.dumps(session_data)
            )
        except Exception as e:
            # Redis 저장 실패해도 세션 ID는 반환 (graceful degradation)
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"[SessionStore] 세션 저장 실패 (무시): {e}")
        
        return session_id
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        세션 조회
        
        Args:
            session_id: 세션 ID
            
        Returns:
            세션 데이터 또는 None (만료/존재하지 않음)
        """
        if self.redis is None:
            return None
        
        key = self._get_session_key(session_id)
        try:
            data = await self.redis.get(key)
            if not data:
                return None
            return json.loads(data)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"[SessionStore] 세션 조회 실패 (무시): {e}")
            return None
    
    async def delete_session(self, session_id: str) -> bool:
        """
        세션 삭제 (로그아웃)
        
        Args:
            session_id: 세션 ID
            
        Returns:
            삭제 성공 여부
        """
        if self.redis is None:
            return False
        
        key = self._get_session_key(session_id)
        try:
            result = await self.redis.delete(key)
            return result > 0
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"[SessionStore] 세션 삭제 실패 (무시): {e}")
            return False
    
    async def refresh_session(self, session_id: str) -> bool:
        """
        세션 TTL 갱신
        
        Args:
            session_id: 세션 ID
            
        Returns:
            갱신 성공 여부
        """
        if self.redis is None:
            return False
        
        key = self._get_session_key(session_id)
        try:
            result = await self.redis.expire(key, int(self.SESSION_TTL.total_seconds()))
            return result
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"[SessionStore] 세션 갱신 실패 (무시): {e}")
            return False


async def get_session_store(redis: Optional[Redis]) -> SessionStore:
    """세션 스토어 의존성"""
    return SessionStore(redis)

