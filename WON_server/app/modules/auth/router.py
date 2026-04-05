# app/modules/auth/router.py
from fastapi import APIRouter, Depends, Response, Header
from redis.asyncio import Redis
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.redis_client import get_redis
from app.core.session_store import SessionStore
from app.utils.response import success, raise_app_error
from .service import AuthService
from .schema import KakaoCallbackRequest, LoginResponse, LogoutResponse

router = APIRouter(tags=["Auth"])


@router.post("/kakao/callback")
async def kakao_callback(
    request: KakaoCallbackRequest,
    response: Response,
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """
    카카오 OAuth 콜백 처리
    
    1. 프론트엔드에서 인가 코드를 받아옴
    2. 카카오 API로 토큰 교환 및 사용자 정보 조회
    3. 세션 생성 (Redis + MySQL)
    4. Set-Cookie로 세션 ID 전달
    """
    try:
        # 세션 스토어와 인증 서비스 초기화
        session_store = SessionStore(redis)
        auth_service = AuthService(db=db, session_store=session_store)
        
        # 카카오 로그인 처리
        session_id, user_data = await auth_service.kakao_login(request.code)
        
        # 쿠키에 세션 ID 설정 (HttpOnly, Secure)
        response.set_cookie(
            key="session_id",
            value=session_id,
            httponly=True,
            secure=False,  # 개발 환경에서는 False, 프로덕션에서는 True
            samesite="lax",
            max_age=7 * 24 * 60 * 60,  # 7일
        )
        
        return success({
            "session_id": session_id,
            "user": user_data
        })
    
    except Exception as e:
        raise_app_error("AUTH-500", description=str(e))


@router.post("/logout")
async def logout(
    response: Response,
    session_id: str = Header(None, alias="Session-Id"),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis)
):
    """
    로그아웃
    
    1. Redis에서 세션 삭제
    2. MySQL USER_SESSIONS에서 세션 삭제
    3. 쿠키 제거
    """
    if not session_id:
        raise_app_error("AUTH-401", description="Session-Id header is missing")
    
    try:
        # 세션 스토어와 인증 서비스 초기화
        session_store = SessionStore(redis)
        auth_service = AuthService(db=db, session_store=session_store)
        
        # Redis와 MySQL에서 세션 삭제
        await auth_service.logout(session_id)
        
        # 쿠키 제거
        response.delete_cookie(key="session_id")
        
        return success({"message": "✅ 로그아웃 성공 (Redis + MySQL)"})
    
    except Exception as e:
        raise_app_error("AUTH-500", description=str(e))


@router.get("/me")
async def get_current_user_info(
    session_id: str = Header(None, alias="Session-Id"),
    redis: Redis = Depends(get_redis)
):
    """
    현재 사용자 정보 조회 (세션 확인용)
    """
    if not session_id:
        raise_app_error("AUTH-401", description="Session-Id header is missing")
    
    session_store = SessionStore(redis)
    session_data = await session_store.get_session(session_id)
    
    if not session_data:
        raise_app_error("AUTH-401", description="Invalid or expired session")
    
    return success(session_data)
