"""
재무 RAG 도구

기업의 재무 데이터를 RAG로 검색하는 MCP 도구입니다.
"""

import sys
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# model 서버의 fs_rag 모듈을 사용하기 위한 경로 추가
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Docker 환경과 로컬 환경 모두 지원
# Docker: /model/src (docker-compose에서 마운트)
# 로컬: PROJECT_ROOT / "model" / "src"
MODEL_SRC_PATH_DOCKER = Path("/model/src")
MODEL_SRC_PATH_LOCAL = PROJECT_ROOT / "model" / "src"

if MODEL_SRC_PATH_DOCKER.exists():
    # Docker 환경: /model/src가 존재하므로 /model을 sys.path에 추가
    # 그러면 from src.fs_rag import pipeline이 작동함
    sys.path.insert(0, str(MODEL_SRC_PATH_DOCKER.parent))  # /model 추가
elif MODEL_SRC_PATH_LOCAL.exists():
    # 로컬 환경
    sys.path.insert(0, str(MODEL_SRC_PATH_LOCAL.parent))
    sys.path.insert(0, str(MODEL_SRC_PATH_LOCAL))

try:
    from src.fs_rag import pipeline as fs_rag_pipeline
    from src.fs_rag.pipeline import PipelineResult
    FS_RAG_AVAILABLE = True
except ImportError as e:
    FS_RAG_AVAILABLE = False
    print(f"⚠️ fs_rag 모듈을 불러올 수 없습니다: {e}")


def search_financial_data(
    company: str,
    metric: str,
    period: Optional[str] = None,
    top_k: int = 5
) -> Dict[str, Any]:
    """
    기업의 재무 데이터를 RAG로 검색합니다.
    
    Args:
        company: 회사명 (예: "삼성전자")
        metric: 지표 (예: "매출액", "영업이익")
        period: 기간 (예: "2024 Q2", optional)
    
    Returns:
        {
            "status": "success" | "error",
            "company": str,
            "metric": str,
            "period": str | None,
            "data": str,  # 검색된 재무 데이터
            "context": list,  # RAG 컨텍스트
            "error": str | None
        }
    """
    if not FS_RAG_AVAILABLE:
        return {
            "status": "error",
            "company": company,
            "metric": metric,
            "period": period,
            "data": None,
            "context": [],
            "error": "fs_rag 모듈을 불러올 수 없습니다. model 서버가 필요합니다."
        }
    
    try:
        # RAG 리소스 로드 (아직 안 로드된 경우)
        if not fs_rag_pipeline.is_ready():
            fs_rag_pipeline.load_resources()
        
        # 쿼리 구성
        query_parts = [company, metric]
        if period:
            query_parts.append(period)
        query = " ".join(query_parts)
        
        # 필터 구성
        filters = {"company_name": company}
        if period:
            # period에서 year, quarter 추출 (예: "2024 Q2" -> year: "2024", quarter: "Q2")
            parts = period.split()
            if len(parts) >= 1:
                filters["year"] = parts[0]
            if len(parts) >= 2:
                filters["quarter"] = parts[1]
        
        logger.info(f"🔍 MCP 재무 데이터 검색: company={company}, metric={metric}, period={period}, filters={filters}")
        
        # RAG 검색 수행
        result: PipelineResult = fs_rag_pipeline.generate_finance_answer(
            query=query,
            filters=filters,
            top_k=top_k,
            llm_callable=None  # MCP 도구는 데이터만 반환, LLM은 클라이언트에서 처리
        )
        
        logger.info(f"📊 RAG 검색 결과: has_relevant_data={result.has_relevant_data}, context_count={len(result.context) if result.context else 0}")
        
        # 결과 포맷팅
        if result.has_relevant_data and result.context:
            # 컨텍스트에서 재무 데이터 추출
            data_text = "\n\n".join([
                ctx.get("text", "") for ctx in result.context
            ])
            
            return {
                "status": "success",
                "company": company,
                "metric": metric,
                "period": period,
                "data": data_text,
                "context": result.context,
                "detected_company": result.detected_company,
                "metadata": result.metadata,
                "error": None
            }
        else:
            logger.warning(f"⚠️ 재무 데이터를 찾을 수 없음: company={company}, metric={metric}, period={period}")
            return {
                "status": "error",
                "company": company,
                "metric": metric,
                "period": period,
                "data": None,
                "context": [],
                "error": f"{company}의 {metric} 데이터를 찾을 수 없습니다."
            }
            
    except Exception as e:
        return {
            "status": "error",
            "company": company,
            "metric": metric,
            "period": period,
            "data": None,
            "context": [],
            "error": f"재무 데이터 검색 중 오류 발생: {str(e)}"
        }


def get_company_list() -> Dict[str, Any]:
    """
    사용 가능한 기업 목록을 반환합니다.
    
    Returns:
        {
            "status": "success" | "error",
            "companies": list[str],
            "error": str | None
        }
    """
    if not FS_RAG_AVAILABLE:
        return {
            "status": "error",
            "companies": [],
            "error": "fs_rag 모듈을 불러올 수 없습니다."
        }
    
    try:
        if not fs_rag_pipeline.is_ready():
            fs_rag_pipeline.load_resources()
        
        companies = fs_rag_pipeline.get_company_list()
        
        return {
            "status": "success",
            "companies": companies,
            "error": None
        }
    except Exception as e:
        return {
            "status": "error",
            "companies": [],
            "error": f"기업 목록 조회 중 오류 발생: {str(e)}"
        }
