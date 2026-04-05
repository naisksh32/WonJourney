from typing import Optional, Tuple
from datetime import datetime
from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.auth.model import UserSession, User


class AuthRepository:
    """
    세션 및 유저 조회/생성 Repository
    - Session-Id → UserSession → User
    """

    def __init__(self, db: Session = Depends(get_db)):
        self.db = db
    
    def get_user_by_oauth_provider_id(
        self, 
        provider: str, 
        oauth_id: str
    ) -> Optional[User]:
        """
        OAuth 제공자와 ID로 사용자 찾기
        (이메일 형식: kakao_{oauth_id}@oauth.local)
        """
        email = f"{provider}_{oauth_id}@oauth.local"
        return (
            self.db.query(User)
            .filter(
                User.oauth_provider == provider,
                User.email == email
            )
            .first()
        )
    
    def create_session_record(
        self, 
        session_id: str, 
        user_id: int,
        expired_at: datetime
    ) -> UserSession:
        """MySQL USER_SESSIONS에 세션 기록 생성"""
        session = UserSession(
            session_id=session_id,
            user_id=user_id,
            expired_at=expired_at
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session
    
    def delete_session_record(self, session_id: str) -> bool:
        """MySQL USER_SESSIONS에서 세션 삭제"""
        result = (
            self.db.query(UserSession)
            .filter(UserSession.session_id == session_id)
            .delete()
        )
        self.db.commit()
        return result > 0

    # ----------------------------
    # Session <-> User FK 연결했을 때 사용 모듈
    # ----------------------------
    # def get_session_with_user(self, session_id: str) -> Optional[UserSession]:
    #     """
    #     session_id 로 USER_SESSIONS 조회 후, 연결된 User까지 로드
    #     """
    #     return (
    #         self.db.query(UserSession)
    #         .join(User, User.id == UserSession.user_id)
    #         .filter(UserSession.session_id == session_id)
    #         .first()
    #     )

    # ----------------------------
    # 별도 FK 연동 없이 -> 2번 조회
    # ----------------------------
    def get_session_and_user(
        self, session_id: str
    ) -> Optional[Tuple[UserSession, User]]:
        """
        1) USER_SESSIONS 에서 session 찾고
        2) USERS 에서 user_id 로 유저 조회
        """
        session = (
            self.db.query(UserSession)
            .filter(UserSession.session_id == session_id)
            .first()
        )
        if session is None or session.user_id is None:
            return None

        user = self.db.query(User).filter(User.id == session.user_id).first()
        if user is None:
            return None

        return session, user
