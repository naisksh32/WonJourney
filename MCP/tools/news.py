"""
뉴스 검색 도구

기업명, 키워드, 날짜로 뉴스를 검색하는 MCP 도구입니다.
Backend API를 호출하여 뉴스 데이터를 조회합니다.
"""

import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import httpx

logger = logging.getLogger(__name__)

# Backend 서버 URL
BACKEND_SERVER_URL = os.getenv("BACKEND_SERVER_URL", "http://back-test:8000")


def search_news_by_keyword(
    keyword: str,
    limit: int = 10,
    days: Optional[int] = None
) -> Dict[str, Any]:
    """
    키워드(기업명)로 뉴스를 검색합니다.
    
    Args:
        keyword: 검색할 키워드/기업명 (예: "삼성전자")
        limit: 반환할 최대 뉴스 개수 (기본값: 10)
        days: 최근 N일 이내 뉴스만 조회 (선택)
    
    Returns:
        {
            "status": "success" | "error",
            "keyword": str,
            "news": list[dict],  # 뉴스 목록
            "total": int,
            "error": str | None
        }
    """
    try:
        logger.info(f"🔍 [DB 뉴스 검색] keyword={keyword}, limit={limit}, days={days}")
        logger.info(f"🔍 [DB 뉴스 검색] Backend 서버 URL: {BACKEND_SERVER_URL}")
        
        # Backend API 호출 (반드시 DB에서 가져옴)
        params = {"keyword": keyword, "limit": limit}
        if days:
            params["days"] = days
        
        api_url = f"{BACKEND_SERVER_URL}/api/v1/news/search"
        logger.info(f"🔍 [DB 뉴스 검색] API 호출: {api_url}, params: {params}")
        
        response = httpx.get(
            api_url,
            params=params,
            timeout=30.0
        )
        response.raise_for_status()
        result = response.json()
        
        logger.info(f"🔍 [DB 뉴스 검색] Backend 응답 상태: {result.get('status')}")
        
        # Backend 응답 형식: {"status": "success", "data": {"news": [...], "total": N}}
        if result.get("status") == "success" and result.get("data"):
            news_data = result["data"]
            news_list = news_data.get("news", [])
            total = news_data.get("total", 0)
            
            logger.info(f"✅ [DB 뉴스 검색] 성공: {total}개 뉴스 조회 (반드시 DB에서 가져옴)")
            
            # 뉴스가 실제로 있는지 확인
            if len(news_list) == 0:
                logger.warning(f"⚠️ [DB 뉴스 검색] 키워드 '{keyword}'로 검색한 결과가 DB에 없습니다.")
            
            return {
                "status": "success",
                "keyword": keyword,
                "news": news_list,
                "total": total,
                "error": None
            }
        else:
            error_msg = result.get("message", "뉴스를 찾을 수 없습니다.")
            logger.warning(f"⚠️ [DB 뉴스 검색] 실패: {error_msg}")
            return {
                "status": "error",
                "keyword": keyword,
                "news": [],
                "total": 0,
                "error": error_msg
            }
        
    except httpx.RequestError as e:
        logger.error(f"Backend 서버 연결 실패: {e}")
        return {
            "status": "error",
            "keyword": keyword,
            "news": [],
            "total": 0,
            "error": f"Backend 서버 연결 실패: {str(e)}"
        }
    except Exception as e:
        logger.error(f"뉴스 검색 실패: {e}")
        return {
            "status": "error",
            "keyword": keyword,
            "news": [],
            "total": 0,
            "error": f"뉴스 검색 중 오류 발생: {str(e)}"
        }


def search_news_by_date_range(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 20
) -> Dict[str, Any]:
    """
    날짜 범위로 최신 뉴스를 조회합니다.
    
    Args:
        start_date: 시작 날짜 (YYYY-MM-DD 형식, 선택)
        end_date: 종료 날짜 (YYYY-MM-DD 형식, 선택)
        limit: 반환할 최대 뉴스 개수 (기본값: 20)
    
    Returns:
        {
            "status": "success" | "error",
            "news": list[dict],
            "total": int,
            "error": str | None
        }
    """
    try:
        logger.info(f"📅 날짜 범위 뉴스 조회: start={start_date}, end={end_date}, limit={limit}")
        
        # TODO: Backend API 구현 필요
        return {
            "status": "error",
            "news": [],
            "total": 0,
            "error": "날짜 범위 뉴스 조회 API가 아직 구현되지 않았습니다."
        }
        
    except Exception as e:
        logger.error(f"날짜 범위 뉴스 조회 실패: {e}")
        return {
            "status": "error",
            "news": [],
            "total": 0,
            "error": f"뉴스 조회 중 오류 발생: {str(e)}"
        }


def get_latest_news(
    limit: int = 10,
    keyword: Optional[str] = None
) -> Dict[str, Any]:
    """
    최신 뉴스를 조회합니다.
    
    Args:
        limit: 반환할 최대 뉴스 개수 (기본값: 10)
        keyword: 필터링할 키워드/기업명 (선택)
    
    Returns:
        {
            "status": "success" | "error",
            "news": list[dict],
            "total": int,
            "error": str | None
        }
    """
    try:
        logger.info(f"📰 [DB 최신 뉴스 조회] limit={limit}, keyword={keyword}")
        logger.info(f"📰 [DB 최신 뉴스 조회] Backend 서버 URL: {BACKEND_SERVER_URL}")
        
        # Backend API 호출 (반드시 DB에서 가져옴)
        params = {"limit": limit}
        if keyword:
            params["keyword"] = keyword
        
        api_url = f"{BACKEND_SERVER_URL}/api/v1/news/latest"
        logger.info(f"📰 [DB 최신 뉴스 조회] API 호출: {api_url}, params: {params}")
        
        response = httpx.get(
            api_url,
            params=params,
            timeout=30.0
        )
        response.raise_for_status()
        result = response.json()
        
        logger.info(f"📰 [DB 최신 뉴스 조회] Backend 응답 상태: {result.get('status')}")
        
        # Backend 응답 형식: {"status": "success", "data": {"news": [...], "total": N}}
        if result.get("status") == "success" and result.get("data"):
            news_data = result["data"]
            news_list = news_data.get("news", [])
            total = news_data.get("total", 0)
            
            logger.info(f"✅ [DB 최신 뉴스 조회] 성공: {total}개 뉴스 조회 (반드시 DB에서 가져옴)")
            
            # 뉴스가 실제로 있는지 확인
            if len(news_list) == 0:
                logger.warning(f"⚠️ [DB 최신 뉴스 조회] DB에 뉴스가 없습니다.")
            
            return {
                "status": "success",
                "news": news_list,
                "total": total,
                "error": None
            }
        else:
            error_msg = result.get("message", "뉴스를 찾을 수 없습니다.")
            logger.warning(f"⚠️ [DB 최신 뉴스 조회] 실패: {error_msg}")
            return {
                "status": "error",
                "news": [],
                "total": 0,
                "error": error_msg
            }
        
    except httpx.RequestError as e:
        logger.error(f"Backend 서버 연결 실패: {e}")
        return {
            "status": "error",
            "news": [],
            "total": 0,
            "error": f"Backend 서버 연결 실패: {str(e)}"
        }
    except Exception as e:
        logger.error(f"최신 뉴스 조회 실패: {e}")
        return {
            "status": "error",
            "news": [],
            "total": 0,
            "error": f"뉴스 조회 중 오류 발생: {str(e)}"
        }

