from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware  # ✅ 프론트 요청(OPTIONS) 허용을 위해 추가
import logging

logger = logging.getLogger(__name__)

from app.modules.auth.router import router as auth_router
from app.modules.users.router import router as users_router
from app.modules.study.router import router as study_router
from app.modules.news.router import router as news_router
from app.modules.market.router import router as market_router
from app.modules.portfolio.router import router as portfolio_router
from app.modules.backtesting.router import router as backtesting_router
from app.modules.chat.router import router as chat_router
from app.modules.heatmap.router import router as heatmap_router, start_heatmap_background, shutdown_heatmap_background
from app.modules.news.router import start_news_background, shutdown_news_background
from app.modules.fs.router import router as fs_router # ✅ fs 라우터 import
from app.modules.admin.router import router as admin_router

from app.modules.test.router import router as test_router

# 모델 등록 (SQLAlchemy가 테이블을 인식하도록)
from app.modules.news.model import News  # noqa: F401
from app.modules.users.model import Theme, StockTheme, UserInterest  # noqa: F401
from app.modules.auth.model import User, UserSession  # noqa: F401

app = FastAPI(title="WON Journey Backend", version="1.0.0")

# CORS 허용 (프론트엔드에서 /api 호출 시 OPTIONS 에러 방지)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 🔧 개발 단계: 모든 출처 허용 (나중엔 프론트 주소만 허용)
    allow_credentials=True,
    allow_methods=["*"],  # 🔧 GET, POST, OPTIONS 등 모든 HTTP 메서드 허용
    allow_headers=["*"],  # 🔧 모든 커스텀 헤더 허용
)

app.include_router(auth_router,        prefix="/api/v1/auth")
app.include_router(users_router,       prefix="/api/v1/users")
app.include_router(study_router,       prefix="/api/v1/study")
app.include_router(news_router,        prefix="/api/v1/news")
app.include_router(market_router,      prefix="/api/v1/market")
app.include_router(portfolio_router,   prefix="/api/v1/portfolios")
app.include_router(backtesting_router, prefix="/api/v1/backtesting")
app.include_router(chat_router,        prefix="/api/v1/chat", tags=["Chat"])
app.include_router(heatmap_router,     prefix="/api/v1/heatmap")
app.include_router(fs_router,          prefix="/api/v1/fs") # ✅ fs 라우터 포함
app.include_router(admin_router,       prefix="/api/v1") # 관리자 라우터
app.include_router(test_router)

@app.get("/")
def health_check():
    return {"message": "Backend is running!"}



@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    우리가 raise 한 HTTPException(detail=...) 그대로 반환
    """
    if isinstance(exc.detail, dict):
        # 우리가 만든 구조면 그대로 JSON 출력
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    else:
        # FastAPI 기본 메시지인 경우
        return JSONResponse(
            status_code=exc.status_code,
            content={"status": "error", "message": exc.detail},
        )

@app.on_event("startup")
async def startup_event():
    # 백그라운드 작업 시작 (실패해도 서버는 계속 실행)
    try:
        await start_heatmap_background()
    except Exception as e:
        logger.error(f"[Main] ❌ 히트맵 백그라운드 시작 실패 (서버는 계속 실행): {e}")
    
    try:
        await start_news_background()
    except Exception as e:
        logger.error(f"[Main] ❌ 뉴스 백그라운드 시작 실패 (서버는 계속 실행): {e}")
    
    # 사용자 관심 산업 캐시 초기화
    try:
        from app.modules.news.service import initialize_user_interests_cache
        from app.db.database import SessionLocal
        
        logger.info("[Main] 사용자 관심 산업 캐시 초기화 시작...")
        db = SessionLocal()
        try:
            initialize_user_interests_cache(db)
        finally:
            db.close()
        logger.info("[Main] ✅ 사용자 관심 산업 캐시 초기화 완료")
    except Exception as e:
        logger.error(f"[Main] ❌ 사용자 관심 산업 캐시 초기화 실패 (서버는 계속 실행): {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """애플리케이션 종료 시 정리 작업"""
    logger.info("[Main] 애플리케이션 종료 중...")
    
    # 백그라운드 작업 종료
    try:
        await shutdown_heatmap_background()
    except Exception as e:
        logger.error(f"[Main] 히트맵 백그라운드 종료 실패: {e}")
    
    try:
        await shutdown_news_background()
    except Exception as e:
        logger.error(f"[Main] 뉴스 백그라운드 종료 실패: {e}")
    
    # Redis 연결 종료
    try:
        from app.db.redis_client import close_redis
        await close_redis()
    except Exception as e:
        logger.error(f"[Main] Redis 연결 종료 실패: {e}")
    
    logger.info("[Main] ✅ 애플리케이션 종료 완료")