# RAG 프롬프트 템플릿과 포멧터. 검색 결과를 LLM 입력 형태로 변환하고, 시스템 지침/답변 포멧을 정의.

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Sequence

from .config import FS_RAG_VERSION, get_settings

logger = logging.getLogger(__name__)

try:
    from . import retriever  # type: ignore
except ImportError:  # pragma: no cover
    retriever = None

try:
    from . import prompt  # type: ignore
except ImportError:  # pragma: no cover
    prompt = None


@dataclass
class PipelineResult:
    answer: str | None
    prompt: str
    context: List[Dict[str, Any]]
    filters: Dict[str, Any] | None
    metadata: Dict[str, Any]


class PipelineNotReadyError(RuntimeError):
    ...