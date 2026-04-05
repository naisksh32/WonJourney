from pydantic import BaseModel
from typing import List, Optional


class ThemeResponse(BaseModel):
    """테마 응답"""
    id: int
    keyword: str


class UserInterestRequest(BaseModel):
    """사용자 관심 산업 요청"""
    theme_ids: List[int]


class UserInterestResponse(BaseModel):
    """사용자 관심 산업 응답"""
    id: int
    user_id: int
    theme_keyword: int
    created_at: str


class UserInfoResponse(BaseModel):
    """사용자 정보 응답"""
    id: int
    name: str
    email: Optional[str] = None
    has_interests: bool  # 관심 산업 선택 여부
