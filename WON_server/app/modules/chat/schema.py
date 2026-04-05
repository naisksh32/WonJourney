from pydantic import BaseModel, Field
from typing import List, Optional, Any


# [NEW] 메시지 구조 정의
class Message(BaseModel):
    role: str
    content: str


# [UPDATE] 요청 스키마 (text -> messages 변경)
class ChatRequest(BaseModel):
    messages: List[Message] = Field(..., description="대화 기록 리스트")
    temperature: float = Field(0.7, description="창의성 조절")


# [UPDATE] 응답 스키마 (result -> reply 변경)
class ChatResponse(BaseModel):
    reply: str = Field(..., description="챗봇의 답변")


# --- RAG 관련 스키마 ---
class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="검색 쿼리")
    company_name: Optional[str] = Field(None, description="특정 회사명 필터 (선택)")
    top_k: int = Field(5, ge=1, le=20, description="반환할 결과 수")


class RAGAnswerRequest(BaseModel):
    query: str = Field(..., min_length=1, description="사용자 질문")
    use_web_search: bool = Field(True, description="웹 검색 폴백 사용 여부")
    top_k: int = Field(5, ge=1, le=10, description="검색할 문서 수")


class RAGContextItem(BaseModel):
    text: str = Field(..., description="컨텍스트 텍스트")
    score: float = Field(..., description="유사도 점수")
    metadata: dict = Field(default_factory=dict, description="메타데이터")


class RAGAnswerResponse(BaseModel):
    status: str = Field(..., description="응답 상태")
    answer: str = Field(..., description="생성된 답변")
    source: str = Field(..., description="답변 소스 (financial_data / web_search / none)")
    detected_company: Optional[str] = Field(None, description="감지된 회사명")
    context_count: int = Field(0, description="사용된 컨텍스트 수")
    contexts: List[RAGContextItem] = Field(default_factory=list, description="사용된 컨텍스트 목록")
    note: Optional[str] = Field(None, description="추가 설명")


class RAGSearchResponse(BaseModel):
    status: str = Field(..., description="응답 상태")
    data: dict = Field(..., description="검색 결과 데이터")


class RAGStatusResponse(BaseModel):
    status: str = Field(..., description="RAG 시스템 상태")
    version: Optional[str] = Field(None, description="RAG 버전")
    error: Optional[str] = Field(None, description="오류 메시지")


class RAGCompanyListResponse(BaseModel):
    status: str = Field(..., description="응답 상태")
    count: int = Field(..., description="회사 수")
    companies: List[str] = Field(..., description="회사명 목록")


class RAGBuildIndexRequest(BaseModel):
    limit: Optional[int] = Field(None, description="처리할 최대 파일 수 (테스트용)")


class RAGBuildIndexResponse(BaseModel):
    status: str = Field(..., description="응답 상태")
    message: str = Field(..., description="결과 메시지")
    document_count: int = Field(..., description="인덱싱된 문서 수")
