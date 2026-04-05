# 패키지 초기화, 핵심 엔트리 포인트

from .config import FS_RAG_VERSION, get_settings
from .pipeline import (
    load_resources,
    unload_resources,
    is_ready,
    build_index,
    generate_finance_answer,
    search_financial_data,
    get_company_list,
    PipelineResult,
    PipelineNotReadyError,
)
from .retriever import (
    retrieve_documents,
    smart_retrieve,
    load_retriever,
    unload_retriever,
)
from .ingest import (
    load_documents,
    get_company_names_mapping,
)
from .embeddings import (
    embed_texts,
    embed_query,
)
from .chat_integration import (
    is_financial_query,
    is_reasoning_query,
    is_simple_data_query,
    is_portfolio_query,  # 포트폴리오 질문 감지
    get_rag_context,
    generate_rag_response,
    generate_hybrid_response,
    remove_repetitions,
)

__all__ = [
    # Config
    "FS_RAG_VERSION",
    "get_settings",
    # Pipeline
    "load_resources",
    "unload_resources",
    "is_ready",
    "build_index",
    "generate_finance_answer",
    "search_financial_data",
    "get_company_list",
    "PipelineResult",
    "PipelineNotReadyError",
    # Retriever
    "retrieve_documents",
    "smart_retrieve",
    "load_retriever",
    "unload_retriever",
    # Ingest
    "load_documents",
    "get_company_names_mapping",
    # Embeddings
    "embed_texts",
    "embed_query",
    # Chat Integration (챗봇 연동)
    "is_financial_query",
    "is_reasoning_query",
    "is_simple_data_query",
    "is_portfolio_query",  # 포트폴리오 질문 감지
    "get_rag_context",
    "generate_rag_response",
    "generate_hybrid_response",
    "remove_repetitions",
]
