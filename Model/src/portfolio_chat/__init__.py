# 포트폴리오 챗봇 모듈
# Llama 3.2 11B를 사용한 빠른 포트폴리오 질문 응답

from .detector import (
    is_portfolio_chat_query,
    is_portfolio_term_query,
    is_personal_portfolio_query,
)
from .terms import (
    PORTFOLIO_TERMS,
    get_term_explanation,
)
from .responder import (
    generate_portfolio_chat_response,
)

__all__ = [
    # 질문 감지
    "is_portfolio_chat_query",
    "is_portfolio_term_query",
    "is_personal_portfolio_query",
    # 용어 사전
    "PORTFOLIO_TERMS",
    "get_term_explanation",
    # 답변 생성
    "generate_portfolio_chat_response",
]

