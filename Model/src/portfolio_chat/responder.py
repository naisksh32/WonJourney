# 포트폴리오 챗봇 응답 생성
# Llama 3.2 11B를 사용한 빠른 응답 생성

import logging
import re
from typing import Any, Callable, Dict, List

from .detector import is_portfolio_term_query, is_personal_portfolio_query
from .terms import get_term_explanation

logger = logging.getLogger(__name__)


# 포트폴리오 챗봇 시스템 프롬프트
PORTFOLIO_CHAT_SYSTEM_PROMPT = """당신은 포트폴리오 투자 전문가입니다. 사용자의 질문에 친절하고 정확하게 답변합니다.

[답변 규칙]
1. 한국어로 답변
2. 간결하고 명확하게 (3-5문장)
3. 구체적인 숫자와 예시 사용
4. 초보 투자자도 이해할 수 있게 쉽게 설명
5. 불필요한 반복 금지

[금지사항]
- 마크다운 서식(**, *, #, ```) 사용 금지
- <reasoning>, <thinking> 태그 사용 금지
- 영어로 답변 금지
"""


def generate_portfolio_chat_response(
    query: str,
    portfolio_data: Dict[str, Any] | None,
    llm_invoke: Callable[[str], Any],
    tavily_search: Callable[[str], List] | None = None,
) -> str:
    """
    포트폴리오 관련 챗봇 답변을 생성합니다.
    
    Args:
        query: 사용자 질문
        portfolio_data: 사용자 포트폴리오 데이터 (없으면 일반 답변)
        llm_invoke: LLM 호출 함수 (Llama 3.2 11B)
        tavily_search: 웹 검색 함수 (복잡한 질문용)
    
    Returns:
        답변 텍스트
    """
    try:
        # 1. 용어 설명 질문 → 사전에서 바로 답변 (LLM 호출 없이 빠르게)
        if is_portfolio_term_query(query):
            term_explanation = get_term_explanation(query)
            if term_explanation:
                logger.info(f"💡 포트폴리오 용어 설명 (사전): {query[:30]}...")
                return term_explanation
        
        # 2. 프롬프트 구성
        prompt_parts = [PORTFOLIO_CHAT_SYSTEM_PROMPT]
        
        # 개인 포트폴리오 데이터가 있으면 추가
        if portfolio_data and is_personal_portfolio_query(query):
            portfolio_context = _format_portfolio_data(portfolio_data)
            prompt_parts.append(f"\n[사용자 포트폴리오 현황]\n{portfolio_context}")
            logger.info("📊 개인 포트폴리오 데이터 포함")
        
        # 3. 복잡한 질문이면 웹 검색 추가
        if tavily_search and _is_complex_query(query):
            try:
                search_query = f"포트폴리오 투자 {query}"
                search_results = tavily_search(search_query)
                if search_results:
                    web_context = "\n[참고 정보]\n" + "\n".join([
                        r.get('content', '')[:200] for r in search_results[:2]
                    ])
                    prompt_parts.append(web_context)
                    logger.info(f"🔍 웹 검색 결과 추가: {len(search_results)}개")
            except Exception as e:
                logger.warning(f"웹 검색 실패: {e}")
        
        # 4. 질문 추가
        prompt_parts.append(f"\n[질문]\n{query}")
        prompt_parts.append("\n[답변]")
        
        full_prompt = "\n".join(prompt_parts)
        
        # 5. LLM 호출 (Llama 3.2 11B)
        logger.info("🦙 Llama 3.2 11B로 포트폴리오 답변 생성 중...")
        response = llm_invoke(full_prompt)
        answer = response.content if hasattr(response, 'content') else str(response)
        
        # 6. 후처리
        answer = _clean_response(answer)
        
        logger.info(f"✅ 포트폴리오 챗봇 답변 생성 완료 ({len(answer)}자)")
        return answer
        
    except Exception as e:
        logger.error(f"🚨 포트폴리오 챗봇 답변 생성 실패: {e}")
        return "죄송합니다. 답변 생성 중 오류가 발생했습니다."


def _format_portfolio_data(data: Dict[str, Any]) -> str:
    """포트폴리오 데이터를 텍스트로 포맷"""
    lines = []
    
    if data.get("name"):
        lines.append(f"- 포트폴리오명: {data['name']}")
    if data.get("total_value"):
        lines.append(f"- 총 평가금액: {data['total_value']:,.0f}원")
    if data.get("budget"):
        lines.append(f"- 투자원금: {data['budget']:,.0f}원")
    if data.get("return_rate") is not None:
        lines.append(f"- 수익률: {data['return_rate']:+.2f}%")
    if data.get("mdd") is not None:
        lines.append(f"- 최대낙폭(MDD): {data['mdd']:.2f}%")
    
    holdings = data.get("holdings", [])
    if holdings:
        lines.append("- 보유 종목:")
        for h in holdings[:5]:  # 최대 5개
            name = h.get("name") or h.get("asset_name", "")
            weight = h.get("weight", 0)
            ret = h.get("return_rate")
            line = f"  · {name}: {weight:.1f}%"
            if ret is not None:
                line += f" (수익률 {ret:+.1f}%)"
            lines.append(line)
    
    return "\n".join(lines) if lines else "포트폴리오 정보 없음"


def _is_complex_query(query: str) -> bool:
    """복잡한 질문인지 판단 (웹 검색 필요)"""
    complex_patterns = [
        '왜', '이유', '원인', '전망', '예상',
        '비교', '차이', '장단점', '추천',
        '어떻게', '방법', '전략',
    ]
    
    for pattern in complex_patterns:
        if pattern in query:
            return True
    
    return False


def _clean_response(text: str) -> str:
    """LLM 응답 후처리"""
    if not text:
        return text
    
    # 1. 태그 제거
    text = re.sub(r'<[^>]+>.*?</[^>]+>', '', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', '', text)
    
    # 2. 마크다운 제거
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
    
    # 3. 반복 제거
    lines = text.split('\n')
    seen = set()
    unique_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and stripped not in seen:
            seen.add(stripped)
            unique_lines.append(line)
        elif not stripped and unique_lines and unique_lines[-1].strip():
            unique_lines.append(line)
    
    return '\n'.join(unique_lines).strip()

