from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from datetime import datetime


class NewsResponse(BaseModel):
    """뉴스 응답 스키마"""
    id: int
    keyword: Optional[str] = None  # 기업명 (news.keyword)
    theme_keyword: Optional[str] = None  # themes.keyword (분류용)
    news: Optional[Any] = None  # JSON 형태의 뉴스 데이터
    created_at: Optional[datetime] = None
    title: Optional[str] = None
    body: Optional[str] = None
    url: Optional[str] = None
    summary: Optional[str] = None
    background: Optional[str] = None
    thinking_about: Optional[str] = None  # context_1, context_2에서 변경
    question: Optional[str] = None  # question_1, question_2에서 변경
    answer: Optional[str] = None  # enum('O','X')
    commentary: Optional[str] = None  # 새로 추가
    sentiment: Optional[Dict[str, str]] = None  # {기업명: "긍정"/"부정"/"중립"}

    class Config:
        from_attributes = True


class NewsListResponse(BaseModel):
    """뉴스 목록 응답 스키마"""
    news: list[NewsResponse] = Field(default_factory=list)
    total: int = 0
    user_interests: list[str] = Field(default_factory=list)  # 사용자의 관심 산업 키워드 목록
