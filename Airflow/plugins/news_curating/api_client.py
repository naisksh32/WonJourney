import requests
import logging

# Docker 네트워크 상의 모델 서버 주소
# (docker-compose.yml에서 서비스 이름을 'model-server'로, 포트를 5001로 설정했음)
MODEL_SERVER_URL = "http://model-server:5001"

logger = logging.getLogger("airflow.task")

class ModelClient:
    """
    Model Server(FastAPI)와 통신하는 전용 클라이언트
    DAG에서는 이 클래스의 함수들만 호출하면 됩니다.
    """

    @staticmethod
    def _handle_response(response: requests.Response, task_name: str) -> list[dict]:
        """
        [내부용] 서버 응답을 검증하고, 알맹이(기사 리스트)만 꺼내는 공통 함수
        """
        try:
            # 1. HTTP 상태 코드 확인 (4xx, 5xx 에러 시 예외 발생)
            response.raise_for_status()
            
            # 2. JSON 파싱
            result = response.json()
            
            # 3. 메타데이터 검증 (Silent Failure 방지)
            # 모델 서버가 { "status": "success", "meta": {...}, "articles": [...] } 형태로 줌
            meta = result.get("meta", {})
            articles = result.get("articles", [])
            
            total = meta.get("total", 0)
            success = meta.get("success", 0)
            
            logger.info(f"[{task_name}] 처리 완료: 총 {total}건 중 {success}건 성공")

            # 🚨 [방어 로직] 요청은 성공했는데, 성공한 기사가 0개라면? -> 파이프라인 중단!
            if total > 0 and success == 0:
                error_msg = f"🚨 [{task_name}] 모델 서버 응답은 OK지만, 모든 기사 처리에 실패했습니다. (Success: 0)"
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            # 4. 껍데기는 버리고 '기사 리스트'만 반환
            return articles

        except requests.exceptions.RequestException as e:
            logger.error(f"🚨 [{task_name}] HTTP 통신 에러: {e}")
            raise e
        except Exception as e:
            logger.error(f"🚨 [{task_name}] 데이터 처리 에러: {e}")
            raise e


    # @staticmethod
    # def process_vectorization(articles: list[dict]) -> list[dict]:
    #     """
    #     [POST] /process/vectorization
    #     요약 및 벡터화 요청
    #     """
    #     if not articles:
    #         logger.warning("벡터화 요청할 기사가 없습니다.")
    #         return []

    #     endpoint = f"{MODEL_SERVER_URL}/process/vectorization"
    #     payload = {"articles": articles}
        
    #     # LLM/모델 연산은 오래 걸리므로 timeout을 넉넉히(5분) 줍니다.
    #     response = requests.post(endpoint, json=payload, timeout=30000)
        
    #     return ModelClient._handle_response(response, "요약/벡터화")


    # @staticmethod
    # def run_clustering(articles: list[dict]) -> list[dict]:
    #     """
    #     [POST] /process/clustering
    #     DBSCAN 클러스터링 요청
    #     """
    #     if not articles:
    #         logger.warning("클러스터링 요청할 기사가 없습니다.")
    #         return []

    #     endpoint = f"{MODEL_SERVER_URL}/process/clustering"
    #     payload = {"articles": articles}
        
    #     response = requests.post(endpoint, json=payload, timeout=30000)
        
    #     return ModelClient._handle_response(response, "클러스터링")


    @staticmethod
    def run_structured_summary(articles: list[dict]) -> list[dict]:
        """
        [POST] /process/structured_summary
        Gemini 구조화 요약 요청
        """
        if not articles:
            logger.warning("구조화 요약 요청할 기사가 없습니다.")
            return []

        endpoint = f"{MODEL_SERVER_URL}/process/structured_summary"
        payload = {"articles": articles}
        
        # Gemini 호출도 오래 걸릴 수 있음
        response = requests.post(endpoint, json=payload, timeout=30000)
        
        return ModelClient._handle_response(response, "구조화 요약")