"""
포트폴리오 분석 도구

포트폴리오를 분석하고 AI 추천을 생성하는 MCP 도구입니다.
model 서버의 /portfolio/analyze API를 호출합니다.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
import httpx

logger = logging.getLogger(__name__)

# Model 서버 URL
MODEL_SERVER_URL = os.getenv("MODEL_SERVER_URL", "http://model-server:5001")


def analyze_portfolio_mcp(
    total_value: float,
    return_rate: float,
    portfolio_return: float,
    market_return: float,
    max_drawdown: float,
    market_drawdown: float,
    initial_value: float = 10000000,
    period_years: int = 2,
    holdings: Optional[List[Dict[str, Any]]] = None,
    available_assets: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    포트폴리오를 분석하고 AI 추천을 생성합니다.
    
    Args:
        total_value: 총 평가금액
        return_rate: 현재 수익률 (%)
        portfolio_return: 백테스팅 포트폴리오 수익률 (%)
        market_return: 시장 수익률 (%)
        max_drawdown: 최대 낙폭 (%)
        market_drawdown: 시장 최대 낙폭 (%)
        initial_value: 초기 투자금 (기본값: 10,000,000)
        period_years: 백테스팅 기간 (년) (기본값: 2)
        holdings: 보유 종목 리스트 (선택)
        available_assets: 투자 가능한 종목 목록 (선택)
    
    Returns:
        {
            "status": "success" | "error",
            "data": str,  # 분석 결과 (JSON 문자열 또는 텍스트)
            "error": str | None
        }
    """
    try:
        # 요청 데이터 구성
        request_data = {
            "total_value": total_value,
            "initial_value": initial_value,
            "return_rate": return_rate,
            "portfolio_return": portfolio_return,
            "market_return": market_return,
            "max_drawdown": max_drawdown,
            "market_drawdown": market_drawdown,
            "period_years": period_years,
            "holdings": holdings or [],
            "available_assets": available_assets or None,
        }
        
        logger.info(f"📊 포트폴리오 분석 요청: {MODEL_SERVER_URL}/portfolio/analyze")
        
        # Model 서버 API 호출
        response = httpx.post(
            f"{MODEL_SERVER_URL}/portfolio/analyze",
            json=request_data,
            timeout=120.0  # 포트폴리오 분석은 시간이 걸릴 수 있음
        )
        response.raise_for_status()
        
        result = response.json()
        
        if result.get("status") == "error":
            return {
                "status": "error",
                "data": "",
                "error": result.get("error", "알 수 없는 오류")
            }
        
        # 분석 결과를 텍스트로 포맷팅
        analysis_text = _format_analysis_result(result)
        
        return {
            "status": "success",
            "data": analysis_text,
            "error": None
        }
        
    except httpx.RequestError as e:
        logger.error(f"Model 서버 연결 실패: {e}")
        return {
            "status": "error",
            "data": "",
            "error": f"Model 서버 연결 실패: {str(e)}"
        }
    except Exception as e:
        logger.error(f"포트폴리오 분석 실패: {e}")
        return {
            "status": "error",
            "data": "",
            "error": f"포트폴리오 분석 실패: {str(e)}"
        }


def _format_analysis_result(result: Dict[str, Any]) -> str:
    """분석 결과를 읽기 쉬운 텍스트로 포맷팅"""
    lines = []
    
    # 백테스팅 분석
    if result.get("returns_analysis"):
        lines.append("=== 수익률 분석 ===")
        lines.append(result["returns_analysis"])
        lines.append("")
    
    if result.get("risk_analysis"):
        lines.append("=== 리스크 분석 ===")
        lines.append(result["risk_analysis"])
        lines.append("")
    
    if result.get("overall_evaluation"):
        lines.append("=== 종합 평가 ===")
        lines.append(result["overall_evaluation"])
        lines.append("")
    
    # AI 추천
    if result.get("portfolio_evaluation"):
        lines.append("=== AI 포트폴리오 평가 ===")
        lines.append(result["portfolio_evaluation"])
        lines.append("")
    
    if result.get("allocation_recommendation"):
        lines.append("=== 자산 배분 추천 ===")
        lines.append(result["allocation_recommendation"])
        lines.append("")
    
    if result.get("action_items"):
        lines.append("=== 실행 가능한 제안 ===")
        lines.append(result["action_items"])
        lines.append("")
    
    if not lines:
        return "분석 결과가 없습니다."
    
    return "\n".join(lines)

