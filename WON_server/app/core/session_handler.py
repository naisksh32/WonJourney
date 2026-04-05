# app/core/session_handler.py
"""
Redis 기반 세션 인증 핸들러
- 개발 환경: Mock 세션 활성화 (USE_MOCK_SESSION=true)
- 프로덕션: 실제 세션 검증
"""
from typing import Dict, Optional
from fastapi import Header, Depends, Cookie
from redis.asyncio import Redis

from app.db.redis_client import get_redis
from app.core.session_store import SessionStore
from app.core.config import settings
from app.utils.response import raise_app_error
import os


async def get_current_user(
    session_id: Optional[str] = Header(default=None, alias="Session-Id"),
    session_id_cookie: Optional[str] = Cookie(default=None, alias="session_id"),
    redis: Optional[Redis] = Depends(get_redis),
) -> Dict:
    """
    현재 사용자 정보 조회 (Redis 기반)
    
    우선순위:
    1. Session-Id 헤더
    2. session_id 쿠키
    3. Mock 세션 (개발 환경 & USE_MOCK_SESSION=true)
    
    Returns:
        user_id, nickname, provider, session_id
    """
    # Mock 세션 활성화 여부 확인
    use_mock_session = os.getenv("USE_MOCK_SESSION", "false").lower() == "true"
    
    # 세션 ID 확인 (헤더 우선, 없으면 쿠키)
    effective_session_id = session_id or session_id_cookie

    # -----------------------
    # ① Mock 세션 (개발 환경)
    # -----------------------
    if not effective_session_id and use_mock_session:
        return {
            "user_id": 1,
            "nickname": "Mock User",
            "provider": "mock",
            "session_id": "mock-session",
        }

    # -----------------------
    # ② 세션 ID가 없으면 인증 실패
    # -----------------------
    if not effective_session_id:
        raise_app_error("AUTH-401", description="Session-Id header or cookie is missing")

    # -----------------------
    # ③ Redis에서 세션 조회
    # -----------------------
    if redis is None:
        # Redis가 없으면 인증 실패 (또는 Mock 세션 사용)
        if use_mock_session:
            return {
                "user_id": 1,
                "nickname": "Mock User (Redis unavailable)",
                "provider": "mock",
                "session_id": effective_session_id or "mock-session",
            }
        raise_app_error("AUTH-500", description="Session service unavailable")
    
    session_store = SessionStore(redis)
    session_data = await session_store.get_session(effective_session_id)
    
    if not session_data:
        raise_app_error("AUTH-401", description="Invalid or expired session")

    # -----------------------
    # ④ 세션 TTL 갱신 (선택)
    # -----------------------
    # await session_store.refresh_session(effective_session_id)
    
    return {
        "user_id": session_data["user_id"],
        "nickname": session_data["nickname"],
        "provider": session_data.get("provider", "unknown"),
        "session_id": effective_session_id,
    }


#----------------기존코드------------------
# from typing import Dict

# from fastapi import Depends, Header

# from app.modules.auth.repository import AuthRepository
# from app.utils.response import raise_app_error


# async def get_session_id(
#     session_id: str | None = Header(default=None, alias="Session-Id")
# ) -> str:
#     """
#     🔐 Session-Id 헤더 추출
#     - 없으면 AUTH-401 (session_invalid)
#     """
#     if not session_id:
#         # 세션 헤더 누락 → 인증 실패
#         raise_app_error("AUTH-401", description="Session-Id header is missing")
#     return session_id


# # ----------------------------
# # Session <-> User FK 연결했을 때 사용 모듈
# # ----------------------------
# # async def get_current_user(
# #     session_id: str = Depends(get_session_id),
# #     auth_repo: AuthRepository = Depends(),
# # ) -> Dict:
# #     """
# #     🔐 공통 사용자 식별 모듈
# #     1) Session-Id → USER_SESSIONS 조회
# #     2) 연결된 USERS 정보 조회
# #     3) (주석처리) expired_at 으로 세션 만료 검증
# #     """

# #     session = auth_repo.get_session_with_user(session_id=session_id)
# #     if session is None or session.user is None:
# #         # 세션이 없거나, 연결된 유저가 없으면 인증 실패
# #         raise_app_error("AUTH-401")

# #     # ----------------------------
# #     # 📌 세션 만료 검증 (나중에 활성화할 코드)
# #     # ----------------------------
# #     # from datetime import datetime, timezone
# #     #
# #     # if session.expired_at is not None:
# #     #     now_utc = datetime.now(timezone.utc)
# #     #
# #     #     # expired_at 이 naive(datetime)라면, timezone 보정 로직 추가 필요
# #     #     # 예: expired_at.replace(tzinfo=timezone.utc)
# #     #
# #     #     if session.expired_at < now_utc:
# #     #         # 만료된 세션 → 재로그인 필요
# #     #         raise_app_error("AUTH-401", description="Session expired")
# #     # ----------------------------

# #     user = session.user

# #     # ✅ 라우터/서비스에서 사용할 공통 유저 정보
# #     return {
# #         "user_id": user.id,
# #         "email": user.email,
# #         "name": user.name,
# #         "role": user.role,
# #         "session_id": session.session_id,
# #     }


# # ----------------------------
# # 별도 FK 연동 없이 -> 2번 조회
# # ----------------------------

# async def get_current_user(
#     session_id: str = Depends(get_session_id),
#     auth_repo: AuthRepository = Depends(),
# ) -> Dict:
#     """
#     🔐 공통 사용자 식별 모듈
#     - session_id -> USER_SESSIONS -> USERS
#     - FK/relationship 없이 동작
#     """

#     result = auth_repo.get_session_and_user(session_id=session_id)
#     if result is None:
#         # 세션 레코드 없음 / user 없음 / user_id 없음 모두 여기서 처리
#         raise_app_error("AUTH-401")

#     session, user = result

#     # --------------- 세션 만료 검증 (나중에 사용할 코드, 지금은 주석) ---------------
#     # from datetime import datetime, timezone
#     #
#     # if session.expired_at is not None:
#     #     now_utc = datetime.now(timezone.utc)
#     #     # expired_at 이 naive 라면 timezone 보정 필요:
#     #     # expired_at = session.expired_at.replace(tzinfo=timezone.utc)
#     #     expired_at = session.expired_at
#     #
#     #     if expired_at < now_utc:
#     #         raise_app_error("AUTH-401")
#     # -----------------------------------------------------------------------

#     return {
#         "user_id": user.id,
#         "email": user.email,
#         "name": user.name,
#         "role": user.role,
#         "session_id": session.session_id,
#     }
