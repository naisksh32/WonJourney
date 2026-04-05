from fastapi import APIRouter, Depends, status
from app.modules.chat.schema import (
    ChatRequest, ChatResponse,
    RAGSearchRequest, RAGSearchResponse,
    RAGAnswerRequest, RAGAnswerResponse,
    RAGStatusResponse, RAGCompanyListResponse,
    RAGBuildIndexRequest, RAGBuildIndexResponse,
)
from app.modules.chat.service import ChatService
from app.modules.chat.repository import ChatRepository
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# 1. 의존성 주입(Dependency Injection) 헬퍼 함수
def get_chat_service():
    repo = ChatRepository()
    return ChatService(repo)


# =============================================================================
# 2. 챗봇 메시지 전송 엔드포인트
# =============================================================================
@router.post(
    "/message",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="챗봇에게 메시지 전송",
    description="대화 기록을 기반으로 챗봇 답변을 생성합니다. 재무 관련 질문은 자동으로 RAG 검색 후 웹 검색으로 폴백됩니다."
)
async def send_message(
    payload: ChatRequest, 
    service: ChatService = Depends(get_chat_service)
):
    """
    프론트엔드로부터 대화 기록(messages)과 설정(temperature)을 받아
    모델 서버를 통해 AI 챗봇의 답변을 생성합니다.
    
    동작 순서:
    1. 재무 관련 질문 감지
    2. 재무 질문이면 RAG로 답변 시도 (재무 데이터 우선)
    3. RAG 답변이 없거나 재무 질문이 아니면 웹 검색 사용
    """
    logger.info(f"[ChatRouter] POST /message 요청 수신")
    logger.info(f"[ChatRouter] 메시지 개수: {len(payload.messages)}")
    logger.info(f"[ChatRouter] Temperature: {payload.temperature}")
    
    try:
        # Service의 process_chat 함수 호출
        response = await service.process_chat(payload)
        logger.info(f"[ChatRouter] ✅ 채팅 응답 생성 완료")
        return response
    except Exception as e:
        logger.error(f"[ChatRouter] ❌ 채팅 요청 처리 실패")
        logger.error(f"[ChatRouter] 에러 타입: {type(e).__name__}")
        logger.error(f"[ChatRouter] 에러 메시지: {str(e)}")
        raise


# =============================================================================
# 3. RAG 전용 엔드포인트
# =============================================================================
@router.post(
    "/rag/answer",
    response_model=RAGAnswerResponse,
    status_code=status.HTTP_200_OK,
    summary="RAG 기반 재무 질문 답변",
    description="재무 데이터를 기반으로 질문에 답변합니다. 데이터 부족 시 웹 검색으로 폴백합니다."
)
async def get_rag_answer(
    payload: RAGAnswerRequest,
    service: ChatService = Depends(get_chat_service)
):
    """
    재무 데이터 기반 RAG 답변을 생성합니다.
    
    - 재무 데이터가 있으면: 재무 정보 기반 답변 반환
    - 재무 데이터가 없고 use_web_search=True: 웹 검색 폴백
    - 재무 데이터가 없고 use_web_search=False: 데이터 없음 응답
    """
    logger.info(f"[ChatRouter] POST /rag/answer 요청: {payload.query[:50]}...")
    try:
        response = await service.get_rag_answer(payload)
        logger.info(f"[ChatRouter] ✅ RAG 답변 생성 완료")
        return response
    except Exception as e:
        logger.error(f"[ChatRouter] ❌ RAG 답변 실패: {e}")
        raise


@router.post(
    "/rag/search",
    response_model=RAGSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="재무 데이터 검색",
    description="재무 데이터만 검색합니다 (LLM 답변 생성 없음)."
)
async def search_financial_data(
    payload: RAGSearchRequest,
    service: ChatService = Depends(get_chat_service)
):
    """
    재무 데이터를 검색만 합니다 (답변 생성 없음).
    특정 회사명을 지정하면 해당 회사 데이터만 검색합니다.
    """
    logger.info(f"[ChatRouter] POST /rag/search 요청: {payload.query[:50]}...")
    try:
        response = await service.search_rag(payload)
        logger.info(f"[ChatRouter] ✅ RAG 검색 완료")
        return response
    except Exception as e:
        logger.error(f"[ChatRouter] ❌ RAG 검색 실패: {e}")
        raise


@router.get(
    "/rag/status",
    response_model=RAGStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="RAG 시스템 상태 확인"
)
async def get_rag_status(
    service: ChatService = Depends(get_chat_service)
):
    """RAG 시스템 준비 상태를 확인합니다."""
    response = await service.get_rag_status()
    return response


@router.get(
    "/rag/companies",
    response_model=RAGCompanyListResponse,
    status_code=status.HTTP_200_OK,
    summary="등록된 회사 목록 조회"
)
async def get_company_list(
    service: ChatService = Depends(get_chat_service)
):
    """RAG 시스템에 등록된 회사 목록을 반환합니다."""
    response = await service.get_company_list()
    return response


@router.post(
    "/rag/build-index",
    response_model=RAGBuildIndexResponse,
    status_code=status.HTTP_200_OK,
    summary="RAG 인덱스 구축",
    description="재무 데이터 JSON 파일을 읽어 벡터 인덱스를 구축합니다. 최초 1회 또는 데이터 업데이트 시 필요합니다."
)
async def build_rag_index(
    payload: RAGBuildIndexRequest = None,
    service: ChatService = Depends(get_chat_service)
):
    """
    재무 데이터 인덱스를 구축합니다.
    
    주의: 시간이 오래 걸릴 수 있습니다 (데이터 양에 따라 수분~수십분).
    """
    logger.info(f"[ChatRouter] POST /rag/build-index 요청")
    try:
        limit = payload.limit if payload else None
        response = await service.build_rag_index(limit)
        logger.info(f"[ChatRouter] ✅ RAG 인덱스 구축 완료")
        return response
    except Exception as e:
        logger.error(f"[ChatRouter] ❌ RAG 인덱스 구축 실패: {e}")
        raise
