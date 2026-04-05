# fs_rag/chat_integration.py
# 챗봇과 RAG 시스템 연동을 위한 모듈
# 재무 질문 감지, RAG 답변 생성, 하이브리드 답변 생성 등

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Tuple

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage

from . import pipeline as fs_rag_pipeline

logger = logging.getLogger(__name__)


# === 질문 유형 감지 함수들 ===

def is_financial_query(query: str) -> bool:
    """
    질문이 재무/실적 관련인지 판단합니다.
    """
    financial_keywords = [
        # 재무제표 관련
        '매출', '매출액', '순이익', '영업이익', '당기순이익', '이익',
        '실적', '분기', '반기', '연간', '연도', '결산',
        '재무', '재무제표', '손익', '손익계산서',
        # 비율/지표 관련
        'ROE', 'ROA', 'PER', 'PBR', 'EPS', '부채비율', '유동비율',
        '성장률', '증가율', '감소', '하락', '상승', '증가',
        '매출원가율', '판매관리비율', '영업이익률', '순이익률',
        '이자보상배율',
        # 현금흐름 관련
        '현금흐름', 'FCF', '잉여현금', '영업현금', 'OCF', 'CAPEX', '투자',
        # 자산/부채 관련
        '자산', '부채', '자본', '유동자산', '고정자산', '비유동자산',
        '유동부채', '비유동부채', '자본금', '이익잉여금',
        # 시간 관련
        'Q1', 'Q2', 'Q3', 'Q4', '1분기', '2분기', '3분기', '4분기',
        '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025',
        '전년', '전분기', '동기',
    ]
    
    query_lower = query.lower()
    for keyword in financial_keywords:
        if keyword.lower() in query_lower:
            return True
    
    return False


def is_reasoning_query(query: str) -> bool:
    """
    추론/이유를 묻는 질문인지 판단합니다.
    이런 질문은 웹 검색(뉴스, 분석 기사)이 더 적합합니다.
    """
    reasoning_keywords = [
        # 이유/원인
        '왜', '이유', '원인', '배경', '요인',
        # 분석/전망
        '어떻게', '전망', '예상', '예측', '분석',
        # 비교/평가  
        '어떨까', '어떤가', '괜찮', '좋을까', '나쁠까',
        # 설명 요청
        '설명해', '뭐야', '뭔가',
    ]
    
    for keyword in reasoning_keywords:
        if keyword in query:
            return True
    
    return False


def is_portfolio_query(query: str) -> bool:
    """
    포트폴리오 분석/추천 질문인지 판단합니다.
    이런 질문은 GPT-OSS-20B (추론 모델)로 처리합니다.
    """
    portfolio_keywords = [
        # 포트폴리오 관련
        '포트폴리오', '포폴', '보유종목', '보유 종목',
        # 분석 요청
        '[포트폴리오 분석]', '포트폴리오 분석',
        # 투자 관련
        '리밸런싱', '비중', '분산투자', '자산배분',
        '수익률', '최대낙폭', 'MDD',
        # 추천/제안
        '추천', '제안', '개선', '조언',
    ]
    
    for keyword in portfolio_keywords:
        if keyword in query:
            return True
    
    return False


def is_news_query(query: str) -> bool:
    """
    뉴스 관련 질문인지 판단합니다.
    이런 질문은 뉴스 튜닝 LLM으로 처리합니다.
    """
    news_keywords = [
        # 뉴스 관련 (핵심 키워드)
        '뉴스', '기사', '보도', '발표', '소식', '이슈', '화제',
        # 최신 정보
        '최근', '오늘', '어제', '이번 주', '이번 달', '최신', '주요',
        # 시장 동향
        '시장 동향', '산업 동향', '업계', '업황', '트렌드', '동향',
        # 이벤트/발표
        '공시', '발행', '상장', '공개',
    ]
    
    query_lower = query.lower()
    
    # 재무 데이터 질문이 아닌 경우에만 뉴스로 판단
    if is_financial_query(query):
        return False
    
    # 뉴스 키워드가 포함되어 있으면 뉴스 질문으로 판단
    for keyword in news_keywords:
        if keyword in query_lower:
            return True
    
    # 회사명 + 뉴스 관련 키워드 조합 확인
    company_patterns = [
        "삼성전자", "SK하이닉스", "LG전자", "카카오", "네이버", "현대차", "기아",
        "POSCO", "포스코", "셀트리온", "아모레퍼시픽", "LG화학", "SK텔레콤",
        "KT", "LG유플러스", "한화", "롯데", "신세계", "이마트", "NAVER", "KAKAO"
    ]
    
    has_company = any(company in query for company in company_patterns)
    has_news_keyword = any(kw in query_lower for kw in ['뉴스', '기사', '소식', '이슈', '최근', '최신', '오늘'])
    
    # 회사명 + 뉴스 키워드 조합이면 뉴스 질문
    if has_company and has_news_keyword:
        return True
    
    return False


def is_simple_data_query(query: str) -> bool:
    """
    단순 데이터 조회 질문인지 판단합니다.
    (예: "매출액 얼마야?", "ROE가 뭐야?")
    """
    simple_patterns = [
        '얼마', '몇', '알려줘', '알려주세요',
        '어때', '어떻게 돼', '어떻게 되',
    ]
    
    # 추론 키워드가 없고, 단순 조회 패턴이 있으면 단순 데이터 질문
    if is_reasoning_query(query):
        return False
    
    for pattern in simple_patterns:
        if pattern in query:
            return True
    
    return True  # 기본적으로 단순 조회로 처리


# === RAG 데이터 조회 함수들 ===

def get_rag_context(query: str) -> Tuple[str | None, str | None]:
    """
    RAG에서 재무 데이터 컨텍스트만 가져옵니다 (답변 생성 X).
    
    Returns:
        (컨텍스트 텍스트, 감지된 회사명)
    """
    if not fs_rag_pipeline.is_ready():
        return None, None
    
    try:
        rag_result = fs_rag_pipeline.generate_finance_answer(
            query=query,
            top_k=5,
            llm_callable=None,
        )
        
        if not rag_result.has_relevant_data or not rag_result.context:
            return None, None
        
        # 컨텍스트 텍스트 생성
        context_text = "\n\n".join([
            ctx.get('text', '') for ctx in rag_result.context[:3]
        ])
        
        return context_text, rag_result.detected_company
    
    except Exception:
        return None, None


def generate_rag_response(
    query: str,
    llm_invoke: Callable[[str], Any],
) -> Tuple[str | None, bool]:
    """
    RAG를 사용하여 재무 데이터 기반 답변을 생성합니다.
    
    Args:
        query: 사용자 질문
        llm_invoke: LLM 호출 함수 (prompt -> response)
    
    Returns:
        (답변 텍스트, 성공 여부)
    """
    if not fs_rag_pipeline.is_ready():
        logger.warning("RAG 시스템이 준비되지 않았습니다.")
        return None, False
    
    try:
        # RAG 검색 및 프롬프트 생성
        rag_result = fs_rag_pipeline.generate_finance_answer(
            query=query,
            top_k=5,
            llm_callable=None,
        )
        
        # 관련 데이터가 있는지 확인
        if not rag_result.has_relevant_data or not rag_result.context:
            logger.info(f"📊 RAG: 관련 재무 데이터 없음 (쿼리: {query[:50]}...)")
            return None, False
        
        logger.info(f"📊 RAG: 재무 데이터 발견! (회사: {rag_result.detected_company}, 문서수: {len(rag_result.context)})")
        
        # LLM으로 답변 생성
        response = llm_invoke(rag_result.prompt)
        answer = _extract_text_from_response(response)
        
        # 반복 문장 제거
        answer = remove_repetitions(answer)
        
        # 빈 답변만 실패 처리
        if not answer or not answer.strip():
            logger.warning("RAG 답변이 비어있습니다.")
            return None, False
        
        return answer, True
    
    except Exception as e:
        logger.exception(f"RAG 답변 생성 실패: {e}")
        return None, False


def generate_hybrid_response(
    query: str,
    rag_context: str,
    company_name: str | None,
    history: List[Dict[str, Any]],
    agent_invoke: Callable[[Dict], Any],
    tavily_search: Callable[[str], List[Dict]] | None = None,
) -> str:
    """
    RAG 데이터와 웹 검색을 결합하여 풍부한 답변을 생성합니다.
    
    Args:
        query: 사용자 질문
        rag_context: RAG에서 가져온 재무 데이터 컨텍스트
        company_name: 감지된 회사명
        history: 대화 기록
        agent_invoke: LangGraph Agent 호출 함수
        tavily_search: (옵션) Tavily 검색 함수 - 명시적 웹 검색용
    
    Returns:
        생성된 답변
    """
    try:
        # 1. 웹 검색 쿼리 생성
        search_query = query
        if company_name:
            search_query = f"{company_name} {query} 실적 분석 이유 뉴스"
        
        logger.info(f"🌐 웹 검색 쿼리: {search_query}")
        
        # 2. Tavily 검색 명시적 호출 (옵션)
        web_search_results = ""
        if tavily_search:
            try:
                results = tavily_search(search_query)
                if results:
                    web_search_results = "\n\n[웹 검색 결과]\n"
                    for i, r in enumerate(results[:3], 1):
                        title = r.get('title', '')
                        content = r.get('content', '')[:300]
                        url = r.get('url', '')
                        web_search_results += f"{i}. {title}\n   {content}...\n   출처: {url}\n\n"
                    logger.info(f"✅ 웹 검색 결과 {len(results)}개 확보")
            except Exception as e:
                logger.warning(f"웹 검색 실패: {e}")
        
        # 3. 입력 메시지 변환
        input_messages = []
        for msg in history:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role == 'user':
                input_messages.append(HumanMessage(content=content))
            elif role == 'assistant':
                input_messages.append(AIMessage(content=content))
        
        # 4. 시스템 프롬프트에 RAG 데이터 + 웹 검색 결과 포함
        hybrid_system_prompt = f"""당신은 재무 분석 전문가입니다. 핵심만 짧게 답변하세요.

[재무 데이터]
{rag_context}
{web_search_results}

[답변 규칙 - 반드시 준수]
1. 핵심 원인 1~2가지만 콕 집어서 설명 (10문장 이내)
2. 숫자 변화는 "A → B" 형식으로 간단히 (예: 78배 → 1.6배)
3. "~할 수 있습니다", "~일 수 있습니다" 같은 애매한 표현 금지
4. "추가 분석 필요", "여러 요인" 같은 회피성 문구 금지
5. 확실한 원인만 단정적으로 말할 것

[좋은 답변 예시]
"2023년 ICR 급락(78배→1.6배)의 핵심 원인은 반도체 불황입니다. 메모리 가격 폭락으로 영업이익이 14조→0.6조로 95% 감소했고, 금리 인상으로 이자비용은 1,800억→4,000억으로 2배 증가했습니다."

위 예시처럼 원인→결과를 명확히, 3~4문장으로 끝내세요."""

        # 5. 웹 검색 결과가 없으면 Agent가 직접 검색하도록 유도
        if not web_search_results:
            # 웹 검색을 유도하는 질문으로 변환
            search_instruction = f"\n\n참고: '{search_query}'를 웹에서 검색하여 변동 이유를 찾아주세요."
            input_messages[-1] = HumanMessage(content=input_messages[-1].content + search_instruction)

        messages_with_context = [SystemMessage(content=hybrid_system_prompt)] + input_messages
        
        # 6. LangGraph Agent 실행
        result = agent_invoke({"messages": messages_with_context})
        
        # 7. 최종 AI 응답 추출
        ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
        if ai_messages:
            final_message = ai_messages[-1]
            answer = _extract_text_from_response(final_message)
            answer = remove_repetitions(answer)
            logger.info(f"✅ 하이브리드 답변 생성 성공")
            return answer
        
        return "죄송합니다. 답변을 생성하지 못했습니다."
    
    except Exception as e:
        logger.exception(f"하이브리드 답변 생성 실패: {e}")
        return f"죄송합니다. 답변 생성 중 오류가 발생했습니다: {e}"


# === 유틸리티 함수들 ===

def _extract_text_from_response(response: Any) -> str:
    """LLM 응답에서 텍스트를 추출합니다."""
    if hasattr(response, 'content'):
        content = response.content
    else:
        content = str(response)
    
    # content가 리스트일 경우 처리
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict) and block.get('type') == 'text':
                text_parts.append(block.get('text', ''))
            elif isinstance(block, str):
                text_parts.append(block)
        return "".join(text_parts)
    
    return content


def remove_repetitions(text: str) -> str:
    """답변에서 반복되는 문장을 제거합니다."""
    if not text:
        return text
    
    lines = text.split('\n')
    seen = set()
    unique_lines = []
    
    for line in lines:
        stripped = line.strip()
        if stripped and stripped not in seen:
            seen.add(stripped)
            unique_lines.append(line)
        elif not stripped:  # 빈 줄은 유지
            unique_lines.append(line)
    
    return '\n'.join(unique_lines)


__all__ = [
    # 질문 유형 감지
    "is_financial_query",
    "is_reasoning_query", 
    "is_simple_data_query",
    # RAG 조회/답변 생성
    "get_rag_context",
    "generate_rag_response",
    "generate_hybrid_response",
    # 유틸리티
    "remove_repetitions",
]