# backend/app/modules/chat/service.py

from app.modules.chat.repository import ChatRepository
from app.modules.chat.schema import (
    ChatRequest, ChatResponse,
    RAGSearchRequest, RAGSearchResponse,
    RAGAnswerRequest, RAGAnswerResponse,
    RAGStatusResponse, RAGCompanyListResponse,
    RAGBuildIndexResponse, RAGContextItem,
)
import logging

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(self, repo: ChatRepository):
        self.repo = repo

    async def process_chat(self, payload: ChatRequest) -> ChatResponse:
        """
        프론트엔드의 채팅 요청을 받아 레포지토리를 통해 모델 서버에 전달하고,
        결과를 반환합니다.
        
        모델 서버의 chatbot_logic.py에서 자동으로:
        1. 재무 관련 질문 감지
        2. RAG 검색 (재무 데이터 우선)
        3. 웹 검색 폴백
        이 처리됩니다.
        """
        logger.info(f"[ChatService] 채팅 요청 처리 시작")
        logger.info(f"[ChatService] 메시지 개수: {len(payload.messages)}")
        logger.debug(f"[ChatService] 첫 번째 메시지: {payload.messages[0].dict() if payload.messages else 'None'}")
        
        try:
            # 1. 레포지토리 호출
            logger.info(f"[ChatService] 모델 서버에 요청 전송 중...")
            model_json_response = await self.repo.request_model_inference(
                messages=payload.messages,
                temperature=payload.temperature
            )
            logger.info(f"[ChatService] ✅ 모델 서버 응답 수신 완료")

            # 2. 응답 추출
            ai_reply = model_json_response.get("reply", "오류: 모델 응답을 찾을 수 없습니다.")
            
            if not ai_reply or ai_reply == "오류: 모델 응답을 찾을 수 없습니다.":
                logger.warning(f"[ChatService] ⚠️ 모델 응답에 'reply' 필드가 없거나 비어있음")
                logger.warning(f"[ChatService] 응답 데이터: {model_json_response}")
            
            logger.info(f"[ChatService] ✅ 채팅 응답 생성 완료 (길이: {len(ai_reply)})")

            # 3. 스키마에 맞춰 반환
            return ChatResponse(reply=ai_reply)
            
        except Exception as e:
            logger.error(f"[ChatService] ❌ 채팅 요청 처리 중 오류 발생")
            logger.error(f"[ChatService] 에러 타입: {type(e).__name__}")
            logger.error(f"[ChatService] 에러 메시지: {str(e)}")
            logger.exception(f"[ChatService] 전체 스택 트레이스:")
            raise

    # ==========================================================================
    # RAG 관련 메서드
    # ==========================================================================
    
    async def get_rag_answer(self, payload: RAGAnswerRequest) -> RAGAnswerResponse:
        """
        RAG 기반 재무 질문 답변을 생성합니다.
        """
        logger.info(f"[ChatService] RAG 답변 요청: {payload.query[:50]}...")
        
        try:
            result = await self.repo.request_rag_answer(
                query=payload.query,
                use_web_search=payload.use_web_search,
                top_k=payload.top_k
            )
            
            # 응답 변환
            contexts = []
            for ctx in result.get("contexts", []):
                contexts.append(RAGContextItem(
                    text=ctx.get("text", ""),
                    score=ctx.get("score", 0),
                    metadata=ctx.get("metadata", {})
                ))
            
            logger.info(f"[ChatService] ✅ RAG 답변 생성 완료")
            
            return RAGAnswerResponse(
                status=result.get("status", "error"),
                answer=result.get("answer", ""),
                source=result.get("source", "none"),
                detected_company=result.get("detected_company"),
                context_count=result.get("context_count", 0),
                contexts=contexts,
                note=result.get("note")
            )
        except Exception as e:
            logger.error(f"[ChatService] ❌ RAG 답변 실패: {e}")
            raise

    async def search_rag(self, payload: RAGSearchRequest) -> RAGSearchResponse:
        """
        재무 데이터를 검색합니다.
        """
        logger.info(f"[ChatService] RAG 검색 요청: {payload.query[:50]}...")
        
        try:
            result = await self.repo.request_rag_search(
                query=payload.query,
                company_name=payload.company_name,
                top_k=payload.top_k
            )
            
            logger.info(f"[ChatService] ✅ RAG 검색 완료")
            
            return RAGSearchResponse(
                status=result.get("status", "error"),
                data=result.get("data", {})
            )
        except Exception as e:
            logger.error(f"[ChatService] ❌ RAG 검색 실패: {e}")
            raise

    async def get_rag_status(self) -> RAGStatusResponse:
        """
        RAG 시스템 상태를 확인합니다.
        """
        result = await self.repo.get_rag_status()
        
        return RAGStatusResponse(
            status=result.get("status", "unknown"),
            version=result.get("version"),
            error=result.get("error")
        )

    async def get_company_list(self) -> RAGCompanyListResponse:
        """
        등록된 회사 목록을 조회합니다.
        """
        logger.info(f"[ChatService] 회사 목록 조회 요청")
        
        try:
            result = await self.repo.get_company_list()
            
            logger.info(f"[ChatService] ✅ 회사 목록 조회 완료: {result.get('count', 0)}개")
            
            return RAGCompanyListResponse(
                status=result.get("status", "error"),
                count=result.get("count", 0),
                companies=result.get("companies", [])
            )
        except Exception as e:
            logger.error(f"[ChatService] ❌ 회사 목록 조회 실패: {e}")
            raise

    async def build_rag_index(self, limit: int = None) -> RAGBuildIndexResponse:
        """
        RAG 인덱스를 구축합니다.
        """
        logger.info(f"[ChatService] RAG 인덱스 구축 요청 (limit: {limit})")
        
        try:
            result = await self.repo.build_rag_index(limit=limit)
            
            logger.info(f"[ChatService] ✅ RAG 인덱스 구축 완료: {result.get('document_count', 0)}개 문서")
            
            return RAGBuildIndexResponse(
                status=result.get("status", "error"),
                message=result.get("message", ""),
                document_count=result.get("document_count", 0)
            )
        except Exception as e:
            logger.error(f"[ChatService] ❌ RAG 인덱스 구축 실패: {e}")
            raise
