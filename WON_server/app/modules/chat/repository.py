import httpx
from fastapi import HTTPException
import logging
from typing import Optional

# 로깅 설정
logger = logging.getLogger(__name__)

# 모델 서버 주소 (docker-compose service name)
MODEL_SERVER_URL = "http://model-server:5001"


class ChatRepository:
    async def request_model_inference(self, messages: list, temperature: float) -> dict:
        """
        모델 서버의 /chat 엔드포인트로 POST 요청을 보냅니다.
        챗봇 로직 내부에서 자동으로 RAG 검색 후 웹 검색 폴백이 처리됩니다.
        """
        url = f"{MODEL_SERVER_URL}/chat"
        
        # Pydantic 모델 리스트를 딕셔너리 리스트로 변환
        history = [msg.dict() for msg in messages]
        
        payload = {
            "messages": history,
            "temperature": temperature
        }

        # 상세 로깅: 요청 시작
        logger.info(f"[ChatRepository] 모델 서버 연결 시도 시작")
        logger.info(f"[ChatRepository] URL: {url}")
        logger.info(f"[ChatRepository] 메시지 개수: {len(messages)}")
        logger.info(f"[ChatRepository] Temperature: {temperature}")
        logger.debug(f"[ChatRepository] 페이로드: {payload}")

        # 모델 서버 헬스 체크 먼저 시도
        health_check_url = f"{MODEL_SERVER_URL}/"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                health_response = await client.get(health_check_url)
                logger.info(f"[ChatRepository] 모델 서버 헬스 체크 성공: {health_response.status_code}")
                logger.debug(f"[ChatRepository] 헬스 체크 응답: {health_response.text[:200]}")
        except Exception as health_error:
            logger.error(f"[ChatRepository] ⚠️ 모델 서버 헬스 체크 실패: {type(health_error).__name__}: {health_error}")
            logger.error(f"[ChatRepository] 모델 서버가 실행 중이지 않거나 접근할 수 없습니다.")
            logger.error(f"[ChatRepository] 확인 사항:")
            logger.error(f"[ChatRepository]   1. docker-compose ps로 model-server 컨테이너가 실행 중인지 확인")
            logger.error(f"[ChatRepository]   2. docker-compose logs model-server로 모델 서버 로그 확인")
            logger.error(f"[ChatRepository]   3. 모델 서버가 모델 로딩 중일 수 있음 (시작 후 시간이 필요할 수 있음)")

        async with httpx.AsyncClient(timeout=600.0) as client:
            try:
                logger.info(f"[ChatRepository] 모델 서버에 POST 요청 전송 중...")
                response = await client.post(url, json=payload, timeout=600.0)
                logger.info(f"[ChatRepository] ✅ 모델 서버 응답 수신: {response.status_code}")
                response.raise_for_status()
                result = response.json()
                logger.info(f"[ChatRepository] ✅ 응답 파싱 완료, reply 길이: {len(result.get('reply', ''))}")
                return result
                
            except httpx.ConnectError as e:
                error_msg = f"모델 서버에 연결할 수 없습니다. (ConnectError)"
                logger.error(f"[ChatRepository] ❌ {error_msg}")
                logger.error(f"[ChatRepository] 에러 타입: {type(e).__name__}")
                logger.error(f"[ChatRepository] 에러 메시지: {str(e)}")
                logger.error(f"[ChatRepository] 연결 시도한 URL: {url}")
                raise HTTPException(status_code=503, detail=error_msg)
                
            except httpx.TimeoutException as e:
                error_msg = f"모델 서버 응답 시간 초과 (TimeoutException)"
                logger.error(f"[ChatRepository] ❌ {error_msg}")
                logger.error(f"[ChatRepository] 에러 타입: {type(e).__name__}")
                logger.error(f"[ChatRepository] 타임아웃 설정: 600초")
                raise HTTPException(status_code=504, detail=error_msg)
                
            except httpx.RequestError as e:
                error_msg = f"모델 서버 요청 오류 (RequestError)"
                logger.error(f"[ChatRepository] ❌ {error_msg}")
                logger.error(f"[ChatRepository] 에러 타입: {type(e).__name__}")
                logger.error(f"[ChatRepository] 에러 메시지: {str(e)}")
                raise HTTPException(status_code=503, detail=f"모델 서버 연결 실패: {str(e)}")
                
            except httpx.HTTPStatusError as e:
                error_msg = f"모델 서버 HTTP 오류: {e.response.status_code}"
                logger.error(f"[ChatRepository] ❌ {error_msg}")
                logger.error(f"[ChatRepository] HTTP 상태 코드: {e.response.status_code}")
                logger.error(f"[ChatRepository] 응답 본문: {e.response.text[:500]}")
                raise HTTPException(status_code=500, detail=f"모델 서버 내부 오류: {e.response.status_code}")
                
            except Exception as e:
                error_msg = f"예상치 못한 오류 발생"
                logger.error(f"[ChatRepository] ❌ {error_msg}")
                logger.error(f"[ChatRepository] 에러 타입: {type(e).__name__}")
                logger.error(f"[ChatRepository] 에러 메시지: {str(e)}")
                logger.exception(f"[ChatRepository] 전체 스택 트레이스:")
                raise HTTPException(status_code=500, detail=f"예상치 못한 오류: {str(e)}")

    async def request_rag_answer(self, query: str, use_web_search: bool = True, top_k: int = 5) -> dict:
        """
        모델 서버의 /rag/answer 엔드포인트로 POST 요청을 보냅니다.
        재무 데이터 기반 RAG 답변을 생성합니다.
        """
        url = f"{MODEL_SERVER_URL}/rag/answer"
        
        payload = {
            "query": query,
            "use_web_search": use_web_search,
            "top_k": top_k
        }

        logger.info(f"[ChatRepository] RAG 답변 요청: {query[:50]}...")

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, timeout=600)
                response.raise_for_status()
                logger.info(f"[ChatRepository] ✅ RAG 답변 수신 완료")
                return response.json()
                
            except httpx.RequestError as e:
                logger.error(f"[ChatRepository] ❌ RAG 서버 연결 실패: {e}")
                raise HTTPException(status_code=503, detail="RAG 서버 연결 실패")
            except httpx.HTTPStatusError as e:
                logger.error(f"[ChatRepository] ❌ RAG 서버 오류: {e.response.text}")
                raise HTTPException(status_code=500, detail="RAG 서버 내부 오류")

    async def request_rag_search(self, query: str, company_name: str = None, top_k: int = 5) -> dict:
        """
        모델 서버의 /rag/search 엔드포인트로 POST 요청을 보냅니다.
        재무 데이터 검색만 수행합니다 (LLM 답변 없음).
        """
        url = f"{MODEL_SERVER_URL}/rag/search"
        
        payload = {
            "query": query,
            "top_k": top_k
        }
        if company_name:
            payload["company_name"] = company_name

        logger.info(f"[ChatRepository] RAG 검색 요청: {query[:50]}...")

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, timeout=60)
                response.raise_for_status()
                logger.info(f"[ChatRepository] ✅ RAG 검색 완료")
                return response.json()
                
            except httpx.RequestError as e:
                logger.error(f"[ChatRepository] ❌ RAG 검색 서버 연결 실패: {e}")
                raise HTTPException(status_code=503, detail="RAG 검색 서버 연결 실패")
            except httpx.HTTPStatusError as e:
                logger.error(f"[ChatRepository] ❌ RAG 검색 서버 오류: {e.response.text}")
                raise HTTPException(status_code=500, detail="RAG 검색 서버 내부 오류")

    async def get_company_list(self) -> dict:
        """
        등록된 회사 목록을 조회합니다.
        """
        url = f"{MODEL_SERVER_URL}/rag/companies"

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=30)
                response.raise_for_status()
                return response.json()
                
            except httpx.RequestError as e:
                logger.error(f"[ChatRepository] ❌ 회사 목록 조회 실패: {e}")
                raise HTTPException(status_code=503, detail="회사 목록 조회 실패")
            except httpx.HTTPStatusError as e:
                logger.error(f"[ChatRepository] ❌ 회사 목록 조회 오류: {e.response.text}")
                raise HTTPException(status_code=500, detail="회사 목록 조회 내부 오류")

    async def get_rag_status(self) -> dict:
        """
        RAG 시스템 상태를 조회합니다.
        """
        url = f"{MODEL_SERVER_URL}/rag/status"

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=10)
                response.raise_for_status()
                return response.json()
                
            except httpx.RequestError as e:
                return {"status": "unavailable", "error": str(e)}
            except httpx.HTTPStatusError as e:
                return {"status": "error", "error": e.response.text}

    async def build_rag_index(self, limit: int = None) -> dict:
        """
        RAG 인덱스를 구축합니다.
        """
        url = f"{MODEL_SERVER_URL}/rag/build-index"
        
        payload = {}
        if limit:
            payload["limit"] = limit

        logger.info(f"[ChatRepository] RAG 인덱스 구축 요청...")

        async with httpx.AsyncClient() as client:
            try:
                # 인덱스 구축은 시간이 오래 걸릴 수 있음
                response = await client.post(url, json=payload, timeout=1800)
                response.raise_for_status()
                logger.info(f"[ChatRepository] ✅ RAG 인덱스 구축 완료")
                return response.json()
                
            except httpx.RequestError as e:
                logger.error(f"[ChatRepository] ❌ 인덱스 구축 서버 연결 실패: {e}")
                raise HTTPException(status_code=503, detail="인덱스 구축 서버 연결 실패")
            except httpx.HTTPStatusError as e:
                logger.error(f"[ChatRepository] ❌ 인덱스 구축 오류: {e.response.text}")
                raise HTTPException(status_code=500, detail="인덱스 구축 내부 오류")
