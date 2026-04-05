from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json

from app.db.database import get_db
from app.db.redis_client import get_redis
from app.core.session_handler import get_current_user
from app.utils.response import success
from app.modules.auth.model import User, UserSession
from app.modules.news.model import News
from app.modules.portfolio.model import Portfolio
from app.modules.users.model import Theme, UserInterest, StockTheme
from app.modules.market.model import AssetInfo
from redis.asyncio import Redis
from pydantic import BaseModel

router = APIRouter(prefix="/admin", tags=["Admin"])

# LSTM 파라미터 스키마
class LSTMParams(BaseModel):
    hidden_size: int = 64
    num_layers: int = 2
    lookback: int = 60
    learning_rate: float = 0.001
    epochs: int = 20
    batch_size: int = 32
    dropout: float = 0.2


@router.get("/stats")
async def get_admin_stats(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """관리자 대시보드 통계"""
    try:
        # 사용자 통계
        total_users = db.query(User).filter(User.deleted_at.is_(None)).count()
        today = datetime.now().date()
        new_users_today = db.query(User).filter(
            func.date(User.created_at) == today,
            User.deleted_at.is_(None)
        ).count()
        
        # 활성 세션 수
        active_sessions = db.query(UserSession).filter(
            UserSession.expired_at > datetime.now()
        ).count()
        
        # 뉴스 통계
        total_news = db.query(News).count()
        news_today = db.query(News).filter(
            func.date(News.created_at) == today
        ).count()
        
        # 포트폴리오 통계
        total_portfolios = db.query(Portfolio).count()
        portfolios_today = db.query(Portfolio).filter(
            func.date(Portfolio.created_at) == today
        ).count()
        
        # 테마 통계
        total_themes = db.query(Theme).count()
        total_user_interests = db.query(UserInterest).count()
        
        # 자산 통계
        total_assets = db.query(AssetInfo).count()
        
        # Redis 통계
        redis_keys = await redis.dbsize()
        
        return success({
            "users": {
                "total": total_users,
                "new_today": new_users_today,
                "active_sessions": active_sessions,
            },
            "news": {
                "total": total_news,
                "new_today": news_today,
            },
            "portfolios": {
                "total": total_portfolios,
                "new_today": portfolios_today,
            },
            "themes": {
                "total": total_themes,
                "user_interests": total_user_interests,
            },
            "assets": {
                "total": total_assets,
            },
            "redis": {
                "keys": redis_keys,
            },
        })
    except Exception as e:
        raise Exception(f"통계 조회 실패: {str(e)}")


@router.get("/users")
async def get_all_users(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """전체 사용자 목록 조회"""
    try:
        users = db.query(User).filter(
            User.deleted_at.is_(None)
        ).offset(skip).limit(limit).all()
        
        # 각 사용자별 통계
        user_list = []
        for user in users:
            portfolio_count = db.query(Portfolio).filter(
                Portfolio.user_id == user.id
            ).count()
            
            interest_count = db.query(UserInterest).filter(
                UserInterest.user_id == user.id
            ).count()
            
            user_list.append({
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "oauth_provider": user.oauth_provider,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "portfolio_count": portfolio_count,
                "interest_count": interest_count,
            })
        
        total = db.query(User).filter(User.deleted_at.is_(None)).count()
        
        return success({
            "users": user_list,
            "total": total,
            "skip": skip,
            "limit": limit,
        })
    except Exception as e:
        raise Exception(f"사용자 목록 조회 실패: {str(e)}")


@router.get("/news")
async def get_all_news(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """전체 뉴스 목록 조회"""
    try:
        news_list = db.query(News).order_by(
            News.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        news_data = []
        for news in news_list:
            news_data.append({
                "id": news.id,
                "title": news.title,
                "keyword": news.keyword,
                "created_at": news.created_at.isoformat() if news.created_at else None,
                "url": news.url,
            })
        
        total = db.query(News).count()
        
        return success({
            "news": news_data,
            "total": total,
            "skip": skip,
            "limit": limit,
        })
    except Exception as e:
        raise Exception(f"뉴스 목록 조회 실패: {str(e)}")


@router.get("/portfolios")
async def get_all_portfolios(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """전체 포트폴리오 목록 조회"""
    try:
        portfolios = db.query(Portfolio).order_by(
            Portfolio.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        portfolio_list = []
        for portfolio in portfolios:
            # 사용자 정보 조회
            user = db.query(User).filter(User.id == portfolio.user_id).first()
            
            portfolio_list.append({
                "id": portfolio.id,
                "name": portfolio.name,
                "user_id": portfolio.user_id,
                "user_name": user.name if user else None,
                "user_email": user.email if user else None,
                "created_at": portfolio.created_at.isoformat() if portfolio.created_at else None,
            })
        
        total = db.query(Portfolio).count()
        
        return success({
            "portfolios": portfolio_list,
            "total": total,
            "skip": skip,
            "limit": limit,
        })
    except Exception as e:
        raise Exception(f"포트폴리오 목록 조회 실패: {str(e)}")


@router.get("/themes")
async def get_all_themes(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """전체 테마 목록 조회"""
    try:
        themes = db.query(Theme).all()
        
        theme_list = []
        for theme in themes:
            # 각 테마별 사용자 수
            user_count = db.query(UserInterest).filter(
                UserInterest.theme_keyword == theme.id
            ).count()
            
            # 각 테마별 주식 수
            stock_count = db.query(StockTheme).filter(
                StockTheme.keyword_id == str(theme.id)
            ).count()
            
            theme_list.append({
                "id": theme.id,
                "keyword": theme.keyword,
                "user_count": user_count,
                "stock_count": stock_count,
            })
        
        return success({
            "themes": theme_list,
            "total": len(theme_list),
        })
    except Exception as e:
        raise Exception(f"테마 목록 조회 실패: {str(e)}")


@router.get("/sessions")
async def get_all_sessions(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """전체 세션 목록 조회"""
    try:
        sessions = db.query(UserSession).filter(
            UserSession.expired_at > datetime.now()
        ).order_by(
            UserSession.expired_at.desc()
        ).offset(skip).limit(limit).all()
        
        session_list = []
        for session in sessions:
            user = db.query(User).filter(User.id == session.user_id).first()
            
            session_list.append({
                "id": session.id,
                "session_id": session.session_id,
                "user_id": session.user_id,
                "user_name": user.name if user else None,
                "user_email": user.email if user else None,
                "expired_at": session.expired_at.isoformat() if session.expired_at else None,
            })
        
        total = db.query(UserSession).filter(
            UserSession.expired_at > datetime.now()
        ).count()
        
        return success({
            "sessions": session_list,
            "total": total,
            "skip": skip,
            "limit": limit,
        })
    except Exception as e:
        raise Exception(f"세션 목록 조회 실패: {str(e)}")


# LSTM 파라미터 관련 상수
REDIS_KEY_LSTM_PARAMS = "admin:lstm:params"
DEFAULT_LSTM_PARAMS = {
    "hidden_size": 64,
    "num_layers": 2,
    "lookback": 60,
    "learning_rate": 0.001,
    "epochs": 20,
    "batch_size": 32,
    "dropout": 0.2,
}


@router.get("/lstm/params")
async def get_lstm_params(
    current_user: dict = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    """LSTM 파라미터 조회"""
    try:
        # Redis에서 파라미터 조회
        params_json = await redis.get(REDIS_KEY_LSTM_PARAMS)
        
        if params_json:
            params = json.loads(params_json)
        else:
            # 기본값 사용
            params = DEFAULT_LSTM_PARAMS.copy()
            # 기본값을 Redis에 저장
            await redis.set(REDIS_KEY_LSTM_PARAMS, json.dumps(params))
        
        return success(params)
    except Exception as e:
        raise Exception(f"LSTM 파라미터 조회 실패: {str(e)}")


@router.post("/lstm/params")
async def update_lstm_params(
    params: LSTMParams = Body(...),
    current_user: dict = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    """LSTM 파라미터 업데이트"""
    try:
        # 파라미터 검증
        params_dict = params.dict()
        
        # Redis에 저장
        await redis.set(REDIS_KEY_LSTM_PARAMS, json.dumps(params_dict))
        
        return success({
            "message": "LSTM 파라미터가 업데이트되었습니다.",
            "params": params_dict
        })
    except Exception as e:
        raise Exception(f"LSTM 파라미터 업데이트 실패: {str(e)}")


@router.post("/lstm/params/reset")
async def reset_lstm_params(
    current_user: dict = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    """LSTM 파라미터 기본값으로 리셋"""
    try:
        # 기본값으로 리셋
        await redis.set(REDIS_KEY_LSTM_PARAMS, json.dumps(DEFAULT_LSTM_PARAMS))
        
        return success({
            "message": "LSTM 파라미터가 기본값으로 리셋되었습니다.",
            "params": DEFAULT_LSTM_PARAMS
        })
    except Exception as e:
        raise Exception(f"LSTM 파라미터 리셋 실패: {str(e)}")

