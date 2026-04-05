"""
MCP 서버 도구를 LangChain Tool로 래핑

챗봇이 MCP 서버의 도구를 자동으로 선택하고 사용할 수 있게 합니다.
"""

import os
import json
import logging
from typing import Optional
from langchain_core.tools import tool
import httpx

logger = logging.getLogger(__name__)

# MCP 서버 URL
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://mcp-server:8090")


def _call_mcp_tool(tool_name: str, arguments: dict) -> str:
    """
    MCP 서버의 도구를 호출합니다.
    
    Args:
        tool_name: 도구 이름 (예: "search_financial_data")
        arguments: 도구 인자
    
    Returns:
        도구 실행 결과 (텍스트)
    """
    try:
        response = httpx.post(
            f"{MCP_SERVER_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            },
            timeout=30.0
        )
        response.raise_for_status()
        
        result = response.json()
        if "error" in result:
            error_msg = result['error'].get('message', '알 수 없는 오류')
            logger.warning(f"MCP 서버 오류 응답: {error_msg}")
            return f"오류: {error_msg}"
        
        # MCP 응답에서 텍스트 추출
        content = result.get("result", {}).get("content", [])
        if content and len(content) > 0:
            text = content[0].get("text", "")
            if text and text != "데이터 없음":
                logger.info(f"✅ MCP 도구 응답 수신: {len(text)}자")
                return text
            else:
                logger.warning(f"⚠️ MCP 도구 응답이 비어있거나 '데이터 없음': {text[:100]}")
                return "데이터 없음"
        
        logger.warning("⚠️ MCP 응답에 content가 없음")
        return "데이터 없음"
        
    except httpx.RequestError as e:
        logger.error(f"MCP 서버 연결 실패: {e}")
        return f"MCP 서버 연결 실패: {str(e)}"
    except Exception as e:
        logger.error(f"MCP 도구 호출 실패: {e}")
        return f"도구 호출 실패: {str(e)}"


@tool
def search_financial_data_tool(company: str, metric: str, period: Optional[str] = None) -> str:
    """
    기업의 재무 데이터를 검색합니다. 질문에 회사명과 재무 지표(매출액, 영업이익, 당기순이익 등)가 포함되어 있으면 반드시 이 도구를 사용하세요.
    
    사용 예시:
    - 질문: "삼성전자 2022년 4분기 당기순이익" → company="삼성전자", metric="당기순이익", period="2022 Q4"
    - 질문: "SK하이닉스 매출액" → company="SK하이닉스", metric="매출액"
    - 질문: "LG전자 영업이익" → company="LG전자", metric="영업이익"
    
    Args:
        company: 회사명 (예: "삼성전자", "SK하이닉스", "LG전자", "카카오")
        metric: 재무 지표 (예: "매출액", "영업이익", "당기순이익", "부채비율", "유동비율", "ROE", "ROA", "이자보상배율")
        period: 기간 (예: "2024 Q2", "2022 Q4", "2023") - 선택사항. 없으면 최신 데이터 반환
    
    Returns:
        해당 기업의 재무 데이터 텍스트 (구체적인 수치 포함)
    """
    logger.info(f"🔍 MCP 도구 호출: search_financial_data({company}, {metric}, {period})")
    
    arguments = {
        "company": company,
        "metric": metric
    }
    if period:
        arguments["period"] = period
    
    return _call_mcp_tool("search_financial_data", arguments)


@tool
def get_company_list_tool() -> str:
    """
    사용 가능한 기업 목록을 반환합니다.
    
    이 도구는 MCP 서버를 통해 기업 목록을 조회합니다.
    
    Returns:
        기업 목록 (JSON 문자열)
    """
    logger.info("🔍 MCP 도구 호출: get_company_list")
    
    return _call_mcp_tool("get_company_list", {})


@tool
def search_news_by_keyword_tool(keyword: str, limit: Optional[int] = None, days: Optional[int] = None) -> str:
    """
    [중요] DB에 저장된 뉴스를 키워드(기업명)로 검색합니다. 질문에 특정 회사명이나 산업 키워드가 포함되어 있으면 반드시 이 도구를 먼저 사용하세요.
    
    이 도구는 DB에 저장된 뉴스 데이터를 반환하므로, 웹 검색보다 정확하고 신뢰할 수 있습니다.
    반환되는 뉴스에는 제목, 요약, 본문 내용, 날짜, URL이 포함되어 있어 투자 인사이트를 제공하는 데 활용할 수 있습니다.
    
    사용 예시:
    - 질문: "삼성전자 최근 뉴스 알려줘" → keyword="삼성전자", limit=5~10
    - 질문: "SK하이닉스 최근 7일 뉴스" → keyword="SK하이닉스", days=7, limit=10
    - 질문: "반도체 산업 최신 소식" → keyword="반도체", limit=10
    - 질문: "카카오 관련 기사" → keyword="카카오", limit=10
    
    Args:
        keyword: 검색할 키워드/기업명 (예: "삼성전자", "SK하이닉스", "반도체", "AI", "카카오")
        limit: 반환할 최대 뉴스 개수 (기본값: 10, 권장: 5~10개, 최대: 50)
        days: 최근 N일 이내 뉴스만 조회 (선택, 예: 7, 30, 최대: 365일)
    
    Returns:
        DB에서 가져온 뉴스 본문 내용을 바탕으로 LLM이 답변을 생성할 수 있도록 반환합니다.
        뉴스의 출처를 명확하게 합니다.
    """
    logger.info(f"🔍 MCP 도구 호출: search_news_by_keyword({keyword}, limit={limit}, days={days})")
    
    arguments = {"keyword": keyword}
    if limit:
        arguments["limit"] = limit
    if days:
        arguments["days"] = days
    
    return _call_mcp_tool("search_news_by_keyword", arguments)


@tool
def get_latest_news_tool(limit: Optional[int] = None, keyword: Optional[str] = None) -> str:
    """
    [중요] DB에 저장된 최신 뉴스를 조회합니다. "최신 뉴스", "오늘 뉴스", "최근 소식", "주요 뉴스" 등의 질문이 있으면 반드시 이 도구를 먼저 사용하세요.
    
    이 도구는 DB에 저장된 뉴스 데이터를 반환하므로, 웹 검색보다 정확하고 신뢰할 수 있습니다.
    반환되는 뉴스에는 제목, 요약, 본문 내용, 날짜, 키워드, URL이 포함되어 있어 투자 인사이트를 제공하는 데 활용할 수 있습니다.
    
    사용 예시:
    - 질문: "최신 뉴스 알려줘" → limit=5~10
    - 질문: "오늘 주요 뉴스 5개" → limit=5
    - 질문: "최근 소식 알려줘" → limit=10
    - 질문: "삼성전자 최신 뉴스" → keyword="삼성전자", limit=10 (또는 search_news_by_keyword_tool 사용 고려)
    
    Args:
        limit: 반환할 최대 뉴스 개수 (기본값: 10, 권장: 5~10개, 최대: 50)
        keyword: 필터링할 키워드/기업명 (선택, 예: "삼성전자", "반도체"). 
                특정 기업 뉴스가 목적이면 search_news_by_keyword_tool 사용을 고려하세요.
    
    Returns:
        DB에서 가져온 최신 뉴스 목록 (제목, 요약, 본문 내용, 날짜, 키워드, URL 포함).
        이 뉴스 내용을 바탕으로 인사이트를 제공해야 합니다.
    """
    logger.info(f"🔍 MCP 도구 호출: get_latest_news(limit={limit}, keyword={keyword})")
    
    arguments = {}
    if limit:
        arguments["limit"] = limit
    if keyword:
        arguments["keyword"] = keyword
    
    return _call_mcp_tool("get_latest_news", arguments)


# MCP 서버 연결 확인
def check_mcp_server() -> bool:
    """MCP 서버가 사용 가능한지 확인"""
    try:
        logger.info(f"🔍 MCP 서버 연결 확인: {MCP_SERVER_URL}/health")
        response = httpx.get(f"{MCP_SERVER_URL}/health", timeout=5.0)
        if response.status_code == 200:
            logger.info(f"✅ MCP 서버 연결 성공: {response.json()}")
            return True
        else:
            logger.warning(f"⚠️ MCP 서버 응답 코드: {response.status_code}")
            return False
    except httpx.ConnectError as e:
        logger.warning(f"⚠️ MCP 서버 연결 실패 (ConnectError): {MCP_SERVER_URL} - {e}")
        return False
    except httpx.TimeoutException:
        logger.warning(f"⚠️ MCP 서버 연결 타임아웃: {MCP_SERVER_URL}")
        return False
    except Exception as e:
        logger.warning(f"⚠️ MCP 서버 확인 중 오류: {type(e).__name__}: {e}")
        return False

