# Pydantic 데이터 모델 정의. 예) FinancialStatement, Indicator, RagDocument, RetrievalFilters, RetrievalResult.

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, MutableMapping, Optional, Sequence, TypedDict


@dataclass(slots=True)
class DocumentPayload:
    doc_id: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RetrievalFilters:
    company_code: Optional[str] = None
    period: Optional[str] = None
    category: Optional[str] = None
    min_year: Optional[int] = None
    max_year: Optional[int] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}
        if self.company_code:
            payload["company_code"] = self.company_code
        if self.period:
            payload["period"] = self.period
        if self.category:
            payload["category"] = self.category
        if self.min_year is not None:
            payload["min_year"] = self.min_year
        if self.max_year is not None:
            payload["max_year"] = self.max_year
        payload.update(self.extra)
        return payload