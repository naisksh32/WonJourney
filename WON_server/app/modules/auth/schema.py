# app/modules/auth/schema.py
from pydantic import BaseModel
from typing import Optional


class KakaoCallbackRequest(BaseModel):
    """카카오 OAuth 콜백 요청"""
    code: str
    state: Optional[str] = None


class KakaoTokenResponse(BaseModel):
    """카카오 토큰 응답"""
    access_token: str
    token_type: str
    refresh_token: str
    expires_in: int
    scope: Optional[str] = None
    refresh_token_expires_in: int


class KakaoUserInfo(BaseModel):
    """카카오 사용자 정보"""
    id: int
    properties: Optional[dict] = None
    kakao_account: Optional[dict] = None


class LoginResponse(BaseModel):
    """로그인 응답"""
    session_id: str
    user: dict


class LogoutResponse(BaseModel):
    """로그아웃 응답"""
    message: str
