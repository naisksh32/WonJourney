# 온라인 검색 로직. 필터 처리, top-k 검색, 스코어 정규화, 중복 제거 등 세부 튜닝 담당.

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import get_settings
from .embeddings import embed_query
from .vector_store import VectorStore, get_store

logger = logging.getLogger(__name__)

_RETRIEVER_LOCK = threading.Lock()
_RETRIEVER: VectorStore | None = None


class RetrieverNotReadyError(RuntimeError):
    """Raised when retriever is not initialized."""


def load_retriever(force: bool = False) -> VectorStore:
    """
    벡터 스토어(Retriever)를 로드합니다.
    
    Args:
        force: True면 기존 인스턴스 무시하고 새로 로드
    
    Returns:
        VectorStore 인스턴스
    """
    global _RETRIEVER
    
    if _RETRIEVER is not None and not force:
        return _RETRIEVER
    
    with _RETRIEVER_LOCK:
        if _RETRIEVER is not None and not force:
            return _RETRIEVER
        
        settings = get_settings()
        
        logger.info(f"Loading retriever from {settings.index_dir}")
        
        _RETRIEVER = get_store(
            index_dir=settings.index_dir,
            dim=settings.embedding_dim,
            backend="naive",  # 현재 지원하는 백엔드
            overwrite=False,
        )
        
        logger.info("Retriever loaded successfully")
        return _RETRIEVER


def unload_retriever() -> None:
    """Retriever 인스턴스를 해제합니다."""
    global _RETRIEVER
    
    with _RETRIEVER_LOCK:
        if _RETRIEVER is not None:
            _RETRIEVER.persist()
            _RETRIEVER = None
            logger.info("Retriever unloaded")


def get_retriever() -> VectorStore:
    """현재 로드된 Retriever 반환 (없으면 로드)"""
    if _RETRIEVER is None:
        return load_retriever()
    return _RETRIEVER


def retrieve_documents(
    *,
    query: str,
    filters: Dict[str, Any] | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> List[Dict[str, Any]]:
    """
    쿼리에 대해 관련 문서를 검색합니다.
    
    Args:
        query: 검색 쿼리 텍스트
        filters: 메타데이터 필터 (예: {"company_name": "삼성전자"})
        top_k: 반환할 최대 문서 수
        score_threshold: 최소 유사도 점수
    
    Returns:
        검색 결과 문서 리스트 (score 기준 내림차순)
    """
    settings = get_settings()
    retriever = get_retriever()
    
    top_k = top_k or settings.top_k
    score_threshold = score_threshold or settings.score_threshold
    
    # 쿼리 임베딩 생성
    try:
        query_embedding = embed_query(query)
    except Exception as e:
        logger.error(f"Failed to embed query: {e}")
        raise
    
    # 벡터 검색 수행
    results = retriever.similarity_search_by_vector(
        vector=query_embedding,
        top_k=top_k * 2,  # 필터링 후 충분한 결과를 위해 여유 있게 검색
        filters=filters,
    )
    
    # 스코어 임계값 필터링
    filtered_results = [
        r for r in results
        if r.get("score", 0) >= score_threshold
    ]
    
    # 중복 제거 (같은 doc_id)
    seen_ids = set()
    unique_results = []
    for r in filtered_results:
        doc_id = r.get("doc_id", "")
        if doc_id not in seen_ids:
            seen_ids.add(doc_id)
            unique_results.append(r)
    
    # top_k 제한
    return unique_results[:top_k]


def retrieve_by_company(
    company_name: str,
    *,
    query: str | None = None,
    top_k: int | None = None,
) -> List[Dict[str, Any]]:
    """
    특정 회사에 대한 문서를 검색합니다.
    
    Args:
        company_name: 회사명
        query: 추가 검색 쿼리 (없으면 회사 전체 문서)
        top_k: 반환할 최대 문서 수
    
    Returns:
        검색 결과 문서 리스트
    """
    settings = get_settings()
    top_k = top_k or settings.top_k
    
    # 회사명을 쿼리에 포함
    search_query = f"{company_name} {query}" if query else f"{company_name} 재무정보 실적"
    
    return retrieve_documents(
        query=search_query,
        filters={"company_name": company_name},
        top_k=top_k,
    )


def extract_company_name_from_query(query: str, company_mapping: Dict[str, str]) -> str | None:
    """
    쿼리에서 회사명을 추출합니다.
    
    Args:
        query: 사용자 쿼리
        company_mapping: 회사명 -> 종목코드 매핑
    
    Returns:
        추출된 회사명 (없으면 None)
    """
    if not company_mapping:
        logger.warning("Company mapping is empty!")
        return None
    
    # 회사명 길이 기준 내림차순 정렬 (더 긴 이름 우선 매칭)
    sorted_names = sorted(company_mapping.keys(), key=len, reverse=True)
    
    for name in sorted_names:
        if name in query:
            logger.info(f"Company detected: '{name}' in query: '{query[:50]}...'")
            return name
    
    return None


def extract_period_from_query(query: str) -> Dict[str, str]:
    """
    쿼리에서 기간(연도, 분기)을 추출합니다.
    
    Args:
        query: 사용자 쿼리
    
    Returns:
        {"year": "2016", "quarter": "Q1"} 형태의 딕셔너리
    """
    import re
    
    result = {}
    
    # 연도 추출 (2016년, 2016, 16년, 24년 등)
    year_patterns = [
        # 4자리 연도 (2016년, 2024년)
        (r'(20[0-2][0-9])년', lambda m: m.group(1)),
        (r'(20[0-2][0-9])\s*년', lambda m: m.group(1)),
        (r'\b(20[0-2][0-9])\b', lambda m: m.group(1)),
        # 2자리 연도 (16년 → 2016, 24년 → 2024)
        (r"'?([0-2][0-9])년", lambda m: f"20{m.group(1)}"),
        (r'\b([1-2][0-9])년', lambda m: f"20{m.group(1)}"),
    ]
    
    for pattern, formatter in year_patterns:
        match = re.search(pattern, query)
        if match:
            result["year"] = formatter(match)
            break
    
    # 분기 추출 (1분기, Q1, 1Q 등)
    quarter_patterns = [
        (r'([1-4])\s*분기', lambda m: f"Q{m.group(1)}"),
        (r'Q([1-4])', lambda m: f"Q{m.group(1)}"),
        (r'([1-4])Q', lambda m: f"Q{m.group(1)}"),
        (r'1사분기|1/4분기|일사분기', lambda m: "Q1"),
        (r'2사분기|2/4분기|이사분기', lambda m: "Q2"),
        (r'3사분기|3/4분기|삼사분기', lambda m: "Q3"),
        (r'4사분기|4/4분기|사사분기', lambda m: "Q4"),
    ]
    
    for pattern, formatter in quarter_patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            result["quarter"] = formatter(match)
            break
    
    if result:
        logger.info(f"Period detected: {result} in query: '{query[:50]}...'")
    
    return result


def smart_retrieve(
    query: str,
    *,
    company_mapping: Dict[str, str] | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> Dict[str, Any]:
    """
    스마트 검색: 쿼리에서 회사명과 기간을 자동 추출하여 검색합니다.
    
    Args:
        query: 사용자 쿼리
        company_mapping: 회사명 -> 종목코드 매핑 (제공하면 회사 필터 적용)
        top_k: 반환할 최대 문서 수
        score_threshold: 최소 유사도 점수
    
    Returns:
        {
            "query": str,
            "detected_company": str | None,
            "detected_period": Dict | None,
            "results": List[Dict],
            "has_relevant_data": bool
        }
    """
    settings = get_settings()
    top_k = top_k or settings.top_k
    
    detected_company = None
    detected_period = None
    filters = {}
    
    # 회사명 추출 시도
    if company_mapping:
        detected_company = extract_company_name_from_query(query, company_mapping)
        if detected_company:
            filters["company_name"] = detected_company
            logger.info(f"Detected company: {detected_company}")
    
    # 기간 추출 시도
    detected_period = extract_period_from_query(query)
    if detected_period:
        if "year" in detected_period:
            filters["year"] = detected_period["year"]
        if "quarter" in detected_period:
            filters["quarter"] = detected_period["quarter"]
        logger.info(f"Detected period: {detected_period}")
    
    # 필터가 비어있으면 None으로 설정
    if not filters:
        filters = None
    
    # 검색 수행
    results = retrieve_documents(
        query=query,
        filters=filters,
        top_k=top_k,
        score_threshold=score_threshold,
    )
    
    # 기간 필터로 결과가 없으면 회사 필터만으로 재검색
    if not results and detected_period and detected_company:
        logger.info("No results with period filter, retrying with company only...")
        results = retrieve_documents(
            query=query,
            filters={"company_name": detected_company},
            top_k=top_k,
            score_threshold=score_threshold,
        )
    
    # 관련 데이터 존재 여부 판단
    has_relevant_data = len(results) > 0 and results[0].get("score", 0) > 0.3
    
    return {
        "query": query,
        "detected_company": detected_company,
        "detected_period": detected_period,
        "results": results,
        "has_relevant_data": has_relevant_data,
    }


__all__ = [
    "load_retriever",
    "unload_retriever",
    "get_retriever",
    "retrieve_documents",
    "retrieve_by_company",
    "smart_retrieve",
    "extract_company_name_from_query",
    "extract_period_from_query",
    "RetrieverNotReadyError",
]
