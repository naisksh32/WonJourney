# 인덱스 경로, 사용 모델 이름, 청크 크기, 검색 파라미터(k, 스코어 임계값), 버전 정보 등을 Pydantic 설정 객체나 상수로 관리.

from __future__ import annotations
from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings
from pydantic import Field

try:
    from pydantic_settings import BaseSettings
except ImportError:
    # 혹시라도 구버전(V1)을 쓰는 경우를 대비한 폴백
    from pydantic import BaseSettings

from pydantic import Field

# --- 경로 상수 ---
PACKAGE_ROOT = Path(__file__).resolve().parent
SRC_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = SRC_ROOT.parent  # /Users/yohan/Desktop/test/model (로컬) 또는 /app (Docker)
PROJECT_ROOT = REPO_ROOT.parent  # /Users/yohan/Desktop/test (로컬)

# Docker 환경 감지 및 경로 설정
_DOCKER_DATA_PATH = Path("/data/processed_data")
_LOCAL_DATA_PATH = PROJECT_ROOT / "backend" / "app" / "modules" / "fs" / "processed_data"

# Docker에서는 /data/processed_data, 로컬에서는 backend 경로 사용
DEFAULT_DATA_ROOT = _DOCKER_DATA_PATH if _DOCKER_DATA_PATH.exists() else _LOCAL_DATA_PATH
DEFAULT_INDEX_DIR = REPO_ROOT / "data" / "vector_store" / "fs_finance"
DEFAULT_LOG_DIR = REPO_ROOT / "logs" / "fs_rag"
# --- 버전 정보 ---
FS_RAG_VERSION = "2025.11.28"
# --- 임베딩/검색 기본값 ---
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_EMBEDDING_DIM = 384
DEFAULT_VECTOR_BACKEND: Literal["faiss", "chroma", "pgvector"] = "faiss"
DEFAULT_TOP_K = 5
DEFAULT_SCORE_THRESHOLD = 0.15
# --- 청크 구성 ---
DEFAULT_CHUNK_CHAR_SIZE = 900
DEFAULT_CHUNK_OVERLAP = 150
MIN_SENTENCE_LENGTH = 30
class FsRagSettings(BaseSettings):
    """Runtime 설정을 환경 변수와 함께 관리."""
    data_root: Path = Field(default=DEFAULT_DATA_ROOT)
    index_dir: Path = Field(default=DEFAULT_INDEX_DIR)
    log_dir: Path = Field(default=DEFAULT_LOG_DIR)
    embedding_model: str = Field(default=DEFAULT_EMBEDDING_MODEL)
    embedding_dim: int = Field(default=DEFAULT_EMBEDDING_DIM)
    vector_backend: Literal["faiss", "chroma", "pgvector"] = Field(
        default=DEFAULT_VECTOR_BACKEND
    )
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, description="검색 결과 수")
    score_threshold: float = Field(
        default=DEFAULT_SCORE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="코사인 유사도 필터"
    )
    chunk_char_size: int = Field(default=DEFAULT_CHUNK_CHAR_SIZE, ge=100)
    chunk_overlap: int = Field(default=DEFAULT_CHUNK_OVERLAP, ge=0)
    min_sentence_length: int = Field(default=MIN_SENTENCE_LENGTH, ge=1)
    class Config:
        env_prefix = "FS_RAG_"
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # 다른 환경 변수 무시 (AWS, Tavily 등)
@lru_cache(maxsize=1)
def get_settings() -> FsRagSettings:
    """환경 변수 기반 싱글톤 설정 반환."""
    return FsRagSettings()
__all__ = [
    "FS_RAG_VERSION",
    "PACKAGE_ROOT",
    "SRC_ROOT",
    "REPO_ROOT",
    "DEFAULT_DATA_ROOT",
    "DEFAULT_INDEX_DIR",
    "DEFAULT_LOG_DIR",
    "DEFAULT_EMBEDDING_MODEL",
    "DEFAULT_EMBEDDING_DIM",
    "DEFAULT_VECTOR_BACKEND",
    "DEFAULT_TOP_K",
    "DEFAULT_SCORE_THRESHOLD",
    "DEFAULT_CHUNK_CHAR_SIZE",
    "DEFAULT_CHUNK_OVERLAP",
    "MIN_SENTENCE_LENGTH",
    "FsRagSettings",
    "get_settings",
]