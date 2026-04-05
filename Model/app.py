from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
from typing import Any

import logging
import os
import sys

from src.chatbot import chatbot_logic
# from src.news_curating import summarize_vector
# from src.news_curating import DBSCAN_clustering
from src.news_curating import structured_summarization
from src.fs_rag import pipeline as fs_rag_pipeline
from src.portfolio_analysis import analyzer as portfolio_analyzer


# --- 로깅 설정 ---
### 만약 logs 파일이 없으면 logs 폴더 생성
if not os.path.exists("logs"):
    os.makedirs("logs")

### 로그 객체 설정
logger = logging.getLogger(__name__)    # 객체 생성
logger.setLevel(logging.INFO)           # 로그 레벨 설정
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")    # 로그 메시지 형식 설정

### --- 핸들러 1: 화면(터미널) 출력용 ---
stream_handler = logging.StreamHandler(sys.stdout)
stream_handler.setFormatter(formatter)
logger.addHandler(stream_handler)

### --- 핸들러 2: 파일 저장용 ---
file_handler = logging.FileHandler("logs/server.log", encoding='utf-8') # 한글 깨짐 방지
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)


# --- Pydantic 모델 정의 ---
### 공통 요소 정의
class Message(BaseModel):
    role: str = Field(..., description='메시지 역할: [user, assistant, system]')
    content: str = Field(..., description='메시지 내용')

### 챗봇 요청
class ChatRequest(BaseModel):
    messages: list[Message] = Field(
        ...,
        description='이전 대화 내역 전체 리스트',
        min_items=1 # 최소 1개 이상의 메시지 필요
    )
    temperature: float = Field(
        0.0,
        ge=0.0, le=1.0,
        description="창의성 조절(0: 정적, 1: 창의적)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "messages": [
                    {"role": "system", "content": "너는 금융 전문가야."},
                    {"role": "user", "content": "오늘 반도체 주가를 알려줘"}
                ],
                "temperature": 0.0
            }
        }
### 챗봇 응답
class ChatResponse(BaseModel):
    reply: str = Field(..., description="챗봇의 응답 메시지")

### 요약 요청
class SummaryRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=50,
        max_length=10000,
        description="요약할 뉴스 원문"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "text": "여기에 요약할 뉴스 원문이 들어갑니다..."
            }
        }
### 요약 응답
class SummaryResponse(BaseModel):
    summary: str = Field(..., description="생성된 요약문")

### 기사 응답
class ArticleListRequest(BaseModel):
    articles: list[dict[str, Any]]

### RAG 검색 요청
class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="검색 쿼리")
    company_name: str | None = Field(None, description="특정 회사명 필터 (선택)")
    top_k: int = Field(5, ge=1, le=20, description="반환할 결과 수")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "삼성전자 2023년 2분기 매출액",
                "company_name": "삼성전자",
                "top_k": 5
            }
        }

### RAG 답변 생성 요청
class RAGAnswerRequest(BaseModel):
    query: str = Field(..., min_length=1, description="사용자 질문")
    use_web_search: bool = Field(True, description="웹 검색 폴백 사용 여부")
    top_k: int = Field(5, ge=1, le=10, description="검색할 문서 수")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "왜 삼성전자는 2023년 2분기에 매출액이 떨어졌지?",
                "use_web_search": True,
                "top_k": 5
            }
        }

### RAG 인덱스 빌드 요청
class RAGBuildIndexRequest(BaseModel):
    limit: int | None = Field(None, description="처리할 최대 파일 수 (테스트용)")


### 포트폴리오 분석 요청
class HoldingItem(BaseModel):
    name: str = Field(..., description="종목명")
    weight: float = Field(..., description="비중 (%)")
    return_rate: float | None = Field(None, description="수익률 (%)")
    sector: str | None = Field(None, description="섹터")
    current_amount: float | None = Field(None, description="현재 평가금액")

class AvailableAsset(BaseModel):
    asset_code: str = Field(..., description="종목 코드")
    asset_name: str = Field(..., description="종목명")
    asset_type: str = Field(..., description="자산 유형 (ST/EF/BD/CH)")
    sector: str | None = Field(None, description="섹터")

class PortfolioAnalysisRequest(BaseModel):
    total_value: float = Field(..., description="총 평가금액")
    initial_value: float = Field(10000000, description="초기 투자금")
    return_rate: float = Field(..., description="현재 수익률 (%)")
    portfolio_return: float = Field(..., description="백테스팅 포트폴리오 수익률 (%)")
    market_return: float = Field(..., description="시장 수익률 (%)")
    max_drawdown: float = Field(..., description="최대 낙폭 (%)")
    market_drawdown: float = Field(..., description="시장 최대 낙폭 (%)")
    period_years: int = Field(2, description="백테스팅 기간 (년)")
    holdings: list[HoldingItem] = Field(default=[], description="보유 종목 리스트")
    available_assets: list[AvailableAsset] | None = Field(None, description="투자 가능한 종목 목록 (DB 기반)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_value": 16420000,
                "initial_value": 10000000,
                "return_rate": 64.20,
                "portfolio_return": 64.20,
                "market_return": 66.30,
                "max_drawdown": 1.57,
                "market_drawdown": 3.52,
                "period_years": 2,
                "holdings": [
                    {"name": "삼성전자", "weight": 30, "return_rate": 12.5, "current_amount": 4926000},
                    {"name": "SK하이닉스", "weight": 20, "return_rate": 45.2, "current_amount": 3284000}
                ]
            }
        }

class PortfolioAnalysisResponse(BaseModel):
    status: str = Field(..., description="처리 상태: success, error")
    # 백테스팅 분석 결과
    returns_analysis: str = Field("", description="수익률 분석")
    risk_analysis: str = Field("", description="리스크 분석")
    overall_evaluation: str = Field("", description="종합 평가")
    # AI 추천
    portfolio_evaluation: str = Field("", description="포트폴리오 종합 평가")
    allocation_recommendation: str = Field("", description="자산 배분 추천")
    action_items: str = Field("", description="실행 가능한 제안")
    # 에러
    error: str | None = Field(None, description="에러 메시지")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 서버 시작! AI 모델들을 로드합니다...")
    # 모델 로드
    await chatbot_logic.load_chatbot_model()      # 챗봇 모델 로드
    structured_summarization.load_summary_model()  # 요약 모델 로드
    
    # RAG 리소스 로드 (임베딩 모델 + 벡터 인덱스)
    try:
        from src.fs_rag.config import get_settings
        import shutil
        settings = get_settings()
        index_file = settings.index_dir / "embeddings.npy"
        
        # 인덱스가 없으면 자동 빌드
        if not index_file.exists():
            logger.info("📦 RAG 인덱스가 없습니다. 자동 빌드를 시작합니다...")
            doc_count = fs_rag_pipeline.build_index()
            logger.info(f"✅ RAG 인덱스 빌드 완료: {doc_count}개 문서")
        
        # 재빌드 재시도 횟수 제한 (무한 반복 방지)
        max_rebuild_attempts = 1  # 1회만 재시도
        rebuild_attempt = 0
        
        while rebuild_attempt <= max_rebuild_attempts:
            try:
                fs_rag_pipeline.load_resources()
                logger.info("✅ RAG 리소스 로드 완료")
                break  # 성공 시 루프 탈출
            except Exception as load_error:
                rebuild_attempt += 1
                
                if rebuild_attempt > max_rebuild_attempts:
                    logger.error(f"🚨 RAG 로드 실패 (최대 재시도 횟수 초과): {load_error}")
                    logger.error("⚠️ RAG 시스템이 준비되지 않았습니다. 재무 질문 답변 기능이 제한될 수 있습니다.")
                    break
                
                logger.warning(f"⚠️ RAG 로드 실패 (시도 {rebuild_attempt}/{max_rebuild_attempts}), 인덱스 재빌드 시도: {load_error}")
                
                # 파일 손상 에러인지 확인
                error_msg = str(load_error).lower()
                is_file_corruption = any(keyword in error_msg for keyword in [
                    "no data left in file", "corrupt", "damaged", "invalid", 
                    "cannot read", "file", "ioerror", "oserror"
                ])
                
                if is_file_corruption:
                    # 파일 손상 의심 시 기존 인덱스 삭제 후 재빌드
                    if settings.index_dir.exists():
                        logger.info("🗑️ 손상된 인덱스 삭제 중...")
                        try:
                            shutil.rmtree(settings.index_dir)
                            logger.info("🗑️ 기존 인덱스 삭제 완료")
                        except Exception as del_error:
                            logger.warning(f"⚠️ 인덱스 삭제 실패 (무시하고 계속): {del_error}")
                    
                    try:
                        doc_count = fs_rag_pipeline.build_index()
                        logger.info(f"✅ RAG 인덱스 재빌드 완료: {doc_count}개 문서")
                        
                        # 재빌드 후 잠시 대기 (파일 시스템 동기화)
                        import time
                        time.sleep(2)
                        
                        # 재빌드 후 즉시 재로드 (다음 루프로)
                        continue
                    except Exception as build_error:
                        logger.error(f"🚨 인덱스 재빌드 실패: {build_error}")
                        import traceback
                        logger.exception(traceback.format_exc())
                        break  # 재빌드 실패 시 종료
                else:
                    # 파일 손상이 아닌 다른 오류인 경우
                    logger.error(f"🚨 파일 손상이 아닌 오류로 인한 로드 실패: {load_error}")
                    break
            
    except Exception as e:
        logger.warning(f"⚠️ RAG 리소스 로드 최종 실패: {e}")

    yield   # ✋ 여기서 대기! (서버가 켜지고 요청을 받는 동안 여기서 멈춰있음)
    
    # 서버가 꺼지고 실행
    logger.info("💤 서버 종료! 리소스를 정리합니다...")
    fs_rag_pipeline.unload_resources()


def check_system_health() -> dict[str, Any]:
    '''
    등록된 모든 모델 및 서비스의 상태를 점검하여 리포트를 반환.
    새로운 모델이 추가되면 'checklist' 딕셔너리에만 추가.
    '''
    # 로드 할 모델의 상태를 담는 딕셔너리
    model_checklist = {
        "chatbot_model": getattr(chatbot_logic, 'llm', None),
        "summarize_model": getattr(structured_summarization, 'summary_llm', None),
        "fs_rag": fs_rag_pipeline.is_ready(),  # RAG 파이프라인 상태
        # news_summarizer: gettart('파일 명', '모델 변수명', None)
    }
    # 모델의 상태를 점검하는 딕셔너리
    report = {}
    is_healthy = True

    # 모든 요소들에 대해 상태 점검
    for name, model_obj in model_checklist.items():
        if model_obj is not None:
            report[name] = "ready"
        else:
            report[name] = "not_loaded"
            is_healthy = False

    return {
        "global_status": "healthy" if is_healthy else "degraded",
        "models": report
    }



# --- FastAPI 앱 초기화 ---
app = FastAPI(lifespan=lifespan)

# --- CORS 설정 ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- API 엔드포인트 ---
### 서비스에 활용될 모델들이 모두 로드 되었는지 확인하는 엔드포인트
@app.get("/")
def health_check():
    """
    전체 모델 서버의 상태를 점검하는 통합 엔드포인트
    """
    health_data = check_system_health()

    return {
        'service': 'FISA Conclave Model Server',
        'version': '1.0.0',
        'health_report': health_data
    }



# @app.post('/process/vectorization')
# def process_news_batch(request: ArticleListRequest):
#     '''
#     기사 리스트를 받아 [요약 -> 벡터화]를 수행하고 반환합니다.
#     '''

#     if summarize_vector.KOBART_MODEL is None or summarize_vector.SENTENCE_MODEL is None:
#         logger.error("🚨 요약 모델이 로드되지 않았습니다. 요청 거부.")
#         raise HTTPException(status_code=503, detail="Summarization Model is not loaded.")

#     try:
#         # 1. 요약 수행
#         summarized_articles = summarize_vector.summarize_body(request.articles)
#         # 2. 벡터화 수행
#         final_articles = summarize_vector.summarize_vector(summarized_articles)
        
#         success_count = sum(1 for a in final_articles if a.get('summary') is not None)
#         total_count = len(final_articles)

#         return {
#             "status": "success",
#             "meta": {
#                 "total": total_count,
#                 "success": success_count,
#                 "failed": total_count - success_count
#             },
#             "articles": final_articles
#         }

#     except Exception as e:
#         logger.error(f"🚨 뉴스 처리 실패: {e}")
#         raise HTTPException(status_code=500, detail=str(e))

# @app.post('/process/clustering')
# def process_clustering(request: ArticleListRequest):
#     '''
#     [Airflow 전용] 백터화된 기사 리스트를 받아 Top 5 클러스터링 후 반환
#     '''
#     try:
#         result_articles = DBSCAN_clustering.clustering(
#             request.articles,
#             dbscan_eps=0.5,
#             dbscan_min_samples=3
#         )
#         count = len(result_articles)

#         return {
#             "status": "success",
#             "meta": {
#                 "total_input": len(request.articles),
#                 "filltered_output": count
#             },
#             "articles": result_articles
#         }
#     except Exception as e:
#         logger.error(f"🚨 클러스터링 처리 실패: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


@app.post('/process/structured_summary')
def process_structured_summary(request: ArticleListRequest):
    # 1. 모델 로드 체크
    if structured_summarization.summary_llm is None:
        # 로드 시도
        structured_summarization.load_summary_model()
        if structured_summarization.summary_llm is None:
             raise HTTPException(status_code=503, detail="Gemini Model is not loaded.")

    try:
        # 2. 요약 실행 (여기까진 성공함)
        result_articles = structured_summarization.make_structured_summary(request.articles)
        
        # 3. ⭐️ [핵심 수정] 성공 개수 카운팅 로직 변경
        # (groq_summary 키는 이제 없으므로, error_msg 유무로 판단)
        success_count = sum(1 for a in result_articles if not a.get('error_msg') and a.get('summary'))
        
        total_count = len(request.articles)
        
        return {
            "status": "success",
            "meta": {
                "total": total_count,
                "success": success_count,
                "failed": total_count - success_count
            },
            "articles": result_articles
        }

    except Exception as e:
        logger.exception("Structured summarization failed")
        raise HTTPException(status_code=500, detail=str(e))




@app.post("/chat", response_model=ChatResponse)
def chat_generate(request: ChatRequest):
    """
    대화 기록(History)을 기반으로 챗봇 답변을 생성합니다.
    """
    # 불러온 모델이 없이 호출을 진행하면 모델이 로드되지 않았다고 에러를 발생
    if chatbot_logic.llm_data is None:
        logger.error("Chatbot model is not loaded.")
        raise HTTPException(status_code=503, detail="Model is currently loading or failed to load.")

    try:
        # 2. Pydantic 리스트 -> 딕셔너리 리스트 변환
        history = [msg.model_dump() for msg in request.messages]
        
        # 3. 챗봇 함수 호출
        ### 챗봇 응답 생성
        ai_reply = chatbot_logic.generate_chat_response(history)
        
        ### 챗봇 응답을 반환
        return ChatResponse(reply=ai_reply)

    # 답변 생성시 오류가 발생하면 예외처리
    except Exception as e:
        logger.exception(f"Chat generation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate chat response")


# --- RAG 관련 엔드포인트 ---
@app.post("/rag/build-index")
def build_rag_index(request: RAGBuildIndexRequest = None):
    """
    재무 데이터 JSON 파일들을 읽어 벡터 인덱스를 구축합니다.
    최초 1회 또는 데이터 업데이트 시 호출이 필요합니다.
    """
    try:
        limit = request.limit if request else None
        doc_count = fs_rag_pipeline.build_index(limit=limit)
        
        # 인덱스 빌드 후 리소스 재로드
        fs_rag_pipeline.load_resources(force=True)
        
        return {
            "status": "success",
            "message": f"인덱스 구축 완료: {doc_count}개 문서 인덱싱됨",
            "document_count": doc_count
        }
    except Exception as e:
        logger.exception(f"Index build failed: {e}")
        raise HTTPException(status_code=500, detail=f"인덱스 구축 실패: {str(e)}")


@app.post("/rag/search")
def search_financial_data(request: RAGSearchRequest):
    """
    재무 데이터를 검색합니다. (RAG 검색만, LLM 답변 없음)
    """
    if not fs_rag_pipeline.is_ready():
        raise HTTPException(
            status_code=503, 
            detail="RAG 시스템이 준비되지 않았습니다. /rag/build-index를 먼저 호출하세요."
        )
    
    try:
        result = fs_rag_pipeline.search_financial_data(
            query=request.query,
            company_name=request.company_name,
            top_k=request.top_k,
        )
        
        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        logger.exception(f"RAG search failed: {e}")
        raise HTTPException(status_code=500, detail=f"검색 실패: {str(e)}")


@app.post("/rag/answer")
def generate_rag_answer(request: RAGAnswerRequest):
    """
    재무 데이터 기반 RAG 답변을 생성합니다.
    재무 데이터가 충분하지 않으면 웹 검색을 통해 보완합니다.
    """
    if not fs_rag_pipeline.is_ready():
        raise HTTPException(
            status_code=503, 
            detail="RAG 시스템이 준비되지 않았습니다. /rag/build-index를 먼저 호출하세요."
        )
    
    if chatbot_logic.llm_data is None:
        raise HTTPException(status_code=503, detail="LLM 모델이 로드되지 않았습니다.")
    
    try:
        # 1. RAG 검색 및 프롬프트 생성
        rag_result = fs_rag_pipeline.generate_finance_answer(
            query=request.query,
            top_k=request.top_k,
            llm_callable=None,  # LLM은 직접 호출
        )
        
        # 2. 재무 데이터 기반 답변 생성 여부 결정
        if rag_result.has_relevant_data and rag_result.context:
            # 재무 데이터가 있으면 RAG 프롬프트 사용
            logger.info(f"📊 재무 데이터 기반 답변 생성 (회사: {rag_result.detected_company})")
            
            # LLM 호출 (데이터 조회용 모델 사용)
            answer = chatbot_logic.llm_data.invoke(rag_result.prompt)
            answer_text = answer.content if hasattr(answer, 'content') else str(answer)
            
            return {
                "status": "success",
                "answer": answer_text,
                "source": "financial_data",
                "detected_company": rag_result.detected_company,
                "context_count": len(rag_result.context),
                "contexts": [
                    {
                        "text": ctx.get("text", "")[:500] + "..." if len(ctx.get("text", "")) > 500 else ctx.get("text", ""),
                        "score": ctx.get("score", 0),
                        "metadata": ctx.get("metadata", {})
                    }
                    for ctx in rag_result.context[:3]  # 상위 3개만 반환
                ]
            }
        
        # 3. 재무 데이터가 없거나 부족하면 웹 검색 사용
        elif request.use_web_search:
            logger.info("🌐 재무 데이터 부족 - 웹 검색 폴백 사용")
            
            # 웹 검색 기반 답변 (기존 챗봇 로직 사용)
            history = [{"role": "user", "content": request.query}]
            web_answer = chatbot_logic.generate_chat_response(history, temperature=0.7)
            
            return {
                "status": "success",
                "answer": web_answer,
                "source": "web_search",
                "detected_company": rag_result.detected_company,
                "context_count": 0,
                "note": "재무 데이터가 부족하여 웹 검색 결과를 사용했습니다."
            }
        
        else:
            return {
                "status": "partial",
                "answer": "관련 재무 데이터를 찾을 수 없습니다. 질문을 더 구체적으로 해주시거나 회사명을 명시해주세요.",
                "source": "none",
                "detected_company": rag_result.detected_company,
                "context_count": 0
            }
    
    except Exception as e:
        logger.exception(f"RAG answer generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"답변 생성 실패: {str(e)}")


@app.get("/rag/companies")
def list_companies():
    """
    등록된 회사 목록을 반환합니다.
    """
    try:
        companies = fs_rag_pipeline.get_company_list()
        return {
            "status": "success",
            "count": len(companies),
            "companies": companies
        }
    except Exception as e:
        logger.exception(f"Company list failed: {e}")
        raise HTTPException(status_code=500, detail=f"회사 목록 조회 실패: {str(e)}")


@app.get("/rag/status")
def rag_status():
    """
    RAG 시스템 상태를 확인합니다.
    """
    return {
        "status": "ready" if fs_rag_pipeline.is_ready() else "not_ready",
        "version": fs_rag_pipeline.FS_RAG_VERSION,
    }


# =============================================================================
# 포트폴리오 분석 엔드포인트
# =============================================================================

@app.post("/portfolio/analyze", response_model=PortfolioAnalysisResponse)
def analyze_portfolio(request: PortfolioAnalysisRequest):
    """
    포트폴리오를 분석하고 AI 추천을 생성합니다.
    GPT-OSS-20B 모델을 사용하여 한글로 분석 결과를 제공합니다.
    
    응답 구조:
    - 백테스팅 분석: returns_analysis, risk_analysis, overall_evaluation
    - AI 추천: portfolio_evaluation, allocation_recommendation, action_items
    """
    logger.info(f"💼 포트폴리오 분석 요청")
    
    # 모델 로드 확인
    if chatbot_logic.llm_reasoning is None:
        logger.error("추론 모델이 로드되지 않았습니다.")
        return PortfolioAnalysisResponse(
            status="error",
            error="추론 모델이 로드되지 않았습니다. 서버를 재시작해주세요."
        )
    
    try:
        # 요청 데이터를 딕셔너리로 변환
        data = {
            "total_value": request.total_value,
            "initial_value": request.initial_value,
            "return_rate": request.return_rate,
            "portfolio_return": request.portfolio_return,
            "market_return": request.market_return,
            "max_drawdown": request.max_drawdown,
            "market_drawdown": request.market_drawdown,
            "period_years": request.period_years,
            "holdings": [h.model_dump() for h in request.holdings],
            "available_assets": [a.model_dump() for a in request.available_assets] if request.available_assets else None,
        }
        
        # 분석 수행
        result = portfolio_analyzer.analyze_from_dict(
            data=data,
            llm_reasoning=chatbot_logic.llm_reasoning
        )
        
        logger.info(f"✅ 포트폴리오 분석 완료 (상태: {result.status})")
        
        return PortfolioAnalysisResponse(
            status=result.status,
            returns_analysis=result.returns_analysis,
            risk_analysis=result.risk_analysis,
            overall_evaluation=result.overall_evaluation,
            portfolio_evaluation=result.portfolio_evaluation,
            allocation_recommendation=result.allocation_recommendation,
            action_items=result.action_items,
            error=result.error
        )
        
    except Exception as e:
        logger.exception(f"포트폴리오 분석 실패: {e}")
        return PortfolioAnalysisResponse(
            status="error",
            error=str(e)
        )