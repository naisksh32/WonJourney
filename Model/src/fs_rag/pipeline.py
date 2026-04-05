# 외부에서 호출할 고수준 함수 모음. 
# 예) load_resources()로 모델/인덱스 로드, generate_finance_answer(query, filters)로 질문 -> 검색 -> 프롬프트 -> LLM 응답까지 오케스트레이션.

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .config import FS_RAG_VERSION, get_settings
from . import retriever
from . import ingest
from .embeddings import embed_texts, get_embedding_model

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """RAG 파이프라인 실행 결과"""
    answer: str | None
    prompt: str
    context: List[Dict[str, Any]]
    filters: Dict[str, Any] | None
    metadata: Dict[str, Any] = field(default_factory=dict)
    has_relevant_data: bool = False
    detected_company: str | None = None


class PipelineNotReadyError(RuntimeError):
    """파이프라인이 준비되지 않았을 때 발생"""
    pass


_RESOURCES_READY = False
_COMPANY_MAPPING: Dict[str, str] = {}


def load_resources(force: bool = False) -> None:
    """
    RAG 파이프라인에 필요한 모든 리소스를 로드합니다.
    - 임베딩 모델
    - 벡터 스토어 (인덱스)
    - 회사명 매핑
    """
    global _RESOURCES_READY, _COMPANY_MAPPING
    
    if _RESOURCES_READY and not force:
        logger.info("Resources already loaded")
        return
    
    logger.info("Loading RAG resources...")
    
    try:
        # 1. 임베딩 모델 로드
        get_embedding_model()
        logger.info("Embedding model loaded")
        
        # 2. Retriever 로드
        retriever.load_retriever(force=force)
        logger.info("Retriever loaded")
        
        # 3. 회사명 매핑 로드
        _COMPANY_MAPPING = ingest.get_company_names_mapping()
        logger.info(f"Company mapping loaded: {len(_COMPANY_MAPPING)} entries")
        # 주요 회사 확인 로그
        sample_companies = ["삼성전자", "SK하이닉스", "현대차", "네이버", "카카오"]
        found = [c for c in sample_companies if c in _COMPANY_MAPPING]
        logger.info(f"Sample companies in mapping: {found}")
        
        _RESOURCES_READY = True
        logger.info("All RAG resources loaded successfully")
        
    except Exception as e:
        logger.error(f"Failed to load resources: {e}")
        raise PipelineNotReadyError(f"Resource loading failed: {e}")


def unload_resources() -> None:
    """모든 리소스를 해제합니다."""
    global _RESOURCES_READY, _COMPANY_MAPPING
    
    retriever.unload_retriever()
    _COMPANY_MAPPING = {}
    _RESOURCES_READY = False
    logger.info("RAG resources unloaded")


def is_ready() -> bool:
    """파이프라인이 준비되었는지 확인"""
    return _RESOURCES_READY


def build_index(data_root: str | None = None, limit: int | None = None) -> int:
    """
    재무 데이터 JSON 파일들을 읽어 벡터 인덱스를 구축합니다.
    
    Args:
        data_root: JSON 파일들이 있는 디렉토리 경로
        limit: 처리할 최대 파일 수 (테스트용)
    
    Returns:
        인덱싱된 문서 수
    """
    from .vector_store import get_store
    
    settings = get_settings()
    
    logger.info("Building vector index...")
    
    # 1. 문서 로드
    documents = ingest.load_documents(data_root, limit=limit)
    if not documents:
        logger.warning("No documents loaded")
        return 0
    
    logger.info(f"Loaded {len(documents)} documents")
    
    # 2. 텍스트 임베딩
    texts = [doc["text"] for doc in documents]
    logger.info("Generating embeddings...")
    embeddings = embed_texts(texts, batch_size=64)
    logger.info(f"Generated {len(embeddings)} embeddings")
    
    # 3. 벡터 스토어에 저장
    store = get_store(
        index_dir=settings.index_dir,
        dim=settings.embedding_dim,
        backend="naive",
        overwrite=True,  # 새로 빌드
    )
    
    store.add_documents(
        ids=[doc["id"] for doc in documents],
        embeddings=embeddings,
        metadatas=[doc["metadata"] for doc in documents],
        texts=texts,
    )
    
    store.persist()
    logger.info(f"Index built and persisted to {settings.index_dir}")
    
    # 저장 완료 후 파일 검증
    emb_path = settings.index_dir / "embeddings.npy"
    if emb_path.exists() and emb_path.stat().st_size > 0:
        logger.info(f"✅ 인덱스 파일 검증 완료: {emb_path.stat().st_size} bytes")
    else:
        logger.error(f"🚨 인덱스 파일 저장 검증 실패: {emb_path}")
        raise RuntimeError(f"인덱스 파일 저장 검증 실패: {emb_path}")
    
    return len(documents)


def _build_rag_prompt(query: str, contexts: List[Dict[str, Any]]) -> str:
    """
    RAG 프롬프트를 생성합니다.
    
    Args:
        query: 사용자 질문
        contexts: 검색된 문서 리스트
    
    Returns:
        LLM에 전달할 프롬프트
    """
    context_text = "\n\n".join([
        f"[자료 {i+1}]\n{ctx.get('text', '')}"
        for i, ctx in enumerate(contexts[:3])  # 상위 3개만 사용
    ])
    
    prompt = f"""재무 데이터 기반으로 핵심만 답변하세요.

[데이터]
{context_text}

[질문]
{query}

[규칙]
- 숫자만 사용, 추측 금지
- 비율 1자리%, 금액 억/조 단위
- 2~3문장으로 끝낼 것
- "~일 수 있습니다" 같은 애매한 표현 금지
- 데이터 없으면 "해당 기간 데이터 없음"

[답변]"""
    return prompt


def generate_finance_answer(
    query: str,
    *,
    filters: Dict[str, Any] | None = None,
    top_k: int | None = None,
    llm_callable: Callable[[str], str] | None = None,
) -> PipelineResult:
    """
    재무 관련 질문에 대한 답변을 생성합니다.
    
    Args:
        query: 사용자 질문
        filters: 메타데이터 필터 (예: {"company_name": "삼성전자"})
        top_k: 검색할 문서 수
        llm_callable: LLM 호출 함수 (없으면 프롬프트만 반환)
    
    Returns:
        PipelineResult with answer, prompt, context, etc.
    """
    global _COMPANY_MAPPING
    
    if not _RESOURCES_READY:
        load_resources()
    
    settings = get_settings()
    top_k = top_k or settings.top_k
    
    # 1. 스마트 검색 수행 (회사명 자동 감지 포함)
    search_result = retriever.smart_retrieve(
        query=query,
        company_mapping=_COMPANY_MAPPING,
        top_k=top_k,
    )
    
    contexts = search_result["results"]
    detected_company = search_result.get("detected_company")
    has_relevant_data = search_result.get("has_relevant_data", False)
    
    # 2. 프롬프트 생성
    prompt = _build_rag_prompt(query, contexts)
    
    # 3. LLM 호출 (제공된 경우)
    answer = None
    if llm_callable and contexts:
        try:
            answer = llm_callable(prompt)
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            answer = f"답변 생성 중 오류가 발생했습니다: {e}"
    
    return PipelineResult(
        answer=answer,
        prompt=prompt,
        context=contexts,
        filters=filters,
        metadata={
            "version": FS_RAG_VERSION,
            "query": query,
            "top_k": top_k,
            "num_contexts": len(contexts),
        },
        has_relevant_data=has_relevant_data,
        detected_company=detected_company,
    )


def search_financial_data(
    query: str,
    *,
    company_name: str | None = None,
    top_k: int = 5,
) -> Dict[str, Any]:
    """
    재무 데이터 검색 API (간단한 인터페이스)
    
    Args:
        query: 검색 쿼리
        company_name: 회사명 (지정하면 해당 회사만 검색)
        top_k: 반환할 결과 수
    
    Returns:
        검색 결과 딕셔너리
    """
    if not _RESOURCES_READY:
        load_resources()
    
    filters = {"company_name": company_name} if company_name else None
    
    results = retriever.retrieve_documents(
        query=query,
        filters=filters,
        top_k=top_k,
    )
    
    return {
        "query": query,
        "company_name": company_name,
        "results": results,
        "count": len(results),
    }


def get_company_list() -> List[str]:
    """등록된 회사 목록 반환"""
    global _COMPANY_MAPPING
    
    if not _COMPANY_MAPPING:
        _COMPANY_MAPPING = ingest.get_company_names_mapping()
    
    # 중복 제거 및 정렬
    return sorted(set(_COMPANY_MAPPING.keys()))


__all__ = [
    "FS_RAG_VERSION",
    "PipelineResult",
    "PipelineNotReadyError",
    "load_resources",
    "unload_resources",
    "is_ready",
    "build_index",
    "generate_finance_answer",
    "search_financial_data",
    "get_company_list",
]