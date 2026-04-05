# app/modules/auth/service.py
import httpx
from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.session_store import SessionStore
from .repository import AuthRepository
from .model import User
from .schema import KakaoTokenResponse, KakaoUserInfo


class AuthService:
    """인증 서비스"""
    
    def __init__(self, db: Session, session_store: SessionStore):
        self.db = db
        self.repo = AuthRepository(db)
        self.session_store = session_store
    
    async def kakao_login(self, code: str) -> tuple[str, dict]:
        """
        카카오 로그인 처리
        
        1. 인가 코드로 액세스 토큰 받기
        2. 액세스 토큰으로 사용자 정보 받기
        3. 사용자 정보 DB에 저장/업데이트
        4. Redis 세션 생성
        5. (선택) MySQL USER_SESSIONS에도 기록
        
        Args:
            code: 카카오 인가 코드
            
        Returns:
            (session_id, user_data): 세션 ID와 사용자 정보
        """
        # 1. 액세스 토큰 받기
        token_data = await self._get_kakao_token(code)
        
        # 2. 사용자 정보 받기
        user_info = await self._get_kakao_user_info(token_data.access_token)
        
        # 3. 사용자 정보 추출
        kakao_id = str(user_info.id)
        nickname = user_info.properties.get("nickname", "사용자") if user_info.properties else "사용자"
        
        # 4. DB에서 사용자 찾기 또는 생성
        user = self.repo.get_user_by_oauth_provider_id("kakao", kakao_id)
        
        if user is None:
            # 신규 사용자 생성
            user = User(
                name=nickname,
                oauth_provider="kakao",
                email=f"kakao_{kakao_id}@oauth.local",  # 임시 이메일
                role="user",
                created_at=datetime.now(timezone.utc),
                agreed_at=datetime.now(timezone.utc)
            )
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        else:
            # 기존 사용자 정보 업데이트
            user.name = nickname
            user.updated_at = datetime.now(timezone.utc)
            self.db.commit()
        
        # 5. Redis 세션 생성
        session_id = await self.session_store.create_session(
            user_id=user.id,
            nickname=nickname,
            provider="kakao"
        )
        
        # 6. (선택) MySQL USER_SESSIONS에도 기록
        self.repo.create_session_record(
            session_id=session_id,
            user_id=user.id,
            expired_at=datetime.now(timezone.utc) + timedelta(days=7)
        )
        
        return session_id, {
            "id": user.id,
            "nickname": nickname,
        }
    
    async def logout(self, session_id: str) -> bool:
        """
        로그아웃 처리
        
        1. Redis에서 세션 삭제
        2. MySQL USER_SESSIONS에서 세션 삭제
        
        Args:
            session_id: 세션 ID
            
        Returns:
            성공 여부
        """
        # 1. Redis에서 세션 삭제
        redis_result = await self.session_store.delete_session(session_id)
        
        # 2. MySQL에서도 세션 삭제
        mysql_result = self.repo.delete_session_record(session_id)
        
        # 둘 중 하나라도 성공하면 True
        return redis_result or mysql_result
    
    async def _get_kakao_token(self, code: str) -> KakaoTokenResponse:
        """카카오 액세스 토큰 받기"""
        token_url = "https://kauth.kakao.com/oauth/token"
        
        data = {
            "grant_type": "authorization_code",
            "client_id": settings.kakao_rest_api_key,
            "redirect_uri": settings.kakao_redirect_uri,
            "code": code,
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=400,
                    detail=f"카카오 토큰 요청 실패: {response.text}"
                )
            
            return KakaoTokenResponse(**response.json())
    
    async def _get_kakao_user_info(self, access_token: str) -> KakaoUserInfo:
        """카카오 사용자 정보 받기"""
        user_info_url = "https://kapi.kakao.com/v2/user/me"
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(user_info_url, headers=headers)
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=400,
                    detail=f"카카오 사용자 정보 요청 실패: {response.text}"
                )
            
            return KakaoUserInfo(**response.json())
