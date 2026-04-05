from dotenv import load_dotenv
load_dotenv()

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from redis.asyncio import Redis
import logging

from app.db.database import get_db
from app.db.redis_client import get_redis
from app.utils.response import success
from app.utils.cache import cache_get_json, cache_set_json, generate_cache_key
from app.modules.market.kis_api import get_price_dict

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Market"])

# 캐시 TTL (초)
MARKET_OVERVIEW_CACHE_TTL = 60  # 1분 (시장 데이터는 실시간성이 중요하지만 API 제한 고려)
MARKET_CHART_CACHE_TTL = 300  # 5분 (차트 데이터는 덜 자주 변경)


# ---------------------------
# 📊 주식 목록 조회
# ---------------------------
@router.get("/assets")
def get_asset_list(
    asset_type: str | None = None,
    asset_code: str | None = None,
    db: Session = Depends(get_db)
):
    from app.modules.market import model as market_models  # 🔹 지연 import (순환 참조 방지)
    query = db.query(market_models.AssetInfo)

    if asset_type:
        query = query.filter(market_models.AssetInfo.asset_type == asset_type)
    if asset_code:
        query = query.filter(market_models.AssetInfo.asset_code == asset_code)

    assets = query.all()
    return success([
        {
            "id": s.id,
            "asset_code": s.asset_code,
            "asset_name": s.asset_name,
            "asset_type": s.asset_type,
            "sector_code": s.sector_code,
            "sector": s.sector,
            "listing_date": s.listing_date.isoformat() if s.listing_date else None,
            "theme": s.theme,
            "dart_no": s.dart_no,
        }
        for s in assets
    ])


# ---------------------------
# 💹 현재가 조회 (KIS API)
# ---------------------------
@router.get("/stock-price/{asset_code}")
def get_stock_price(asset_code: str):
    result = get_price_dict(asset_code)
    return success(result)


# ---------------------------
# 🔥 테스트용 라우트
# ---------------------------
@router.get("/heatmap")
async def get_heatmap():
    return success({"data": []})


@router.get("/stocks/{sector_code}")
async def get_financial_visualization(sector_code: str):
    return success({"sector_code": sector_code, "visualizations": []})


# ---------------------------
# 📈 시장 개요 조회 (코스피, 코스닥, 미국증시, 환율) - 캐싱 적용
# ---------------------------
@router.get("/overview")
async def get_market_overview(redis: Redis = Depends(get_redis)):
    from app.modules.market.kis_api import get_market_overview
    
    cache_key = generate_cache_key("market:overview")
    
    try:
        # 캐시에서 조회
        cached_result = await cache_get_json(redis, cache_key)
        if cached_result:
            logger.info("[MarketRouter] ✅ 캐시에서 시장 개요 반환")
            return success(cached_result)
        
        # 캐시에 없으면 API 호출
        logger.info("[MarketRouter] 캐시 미스, KIS API 호출 시작")
        result = get_market_overview()
        
        # 결과를 캐시에 저장
        await cache_set_json(redis, cache_key, result, ex=MARKET_OVERVIEW_CACHE_TTL)
        logger.info("[MarketRouter] ✅ 시장 개요 조회 완료 (캐시 저장됨)")
        
        return success(result)
    except Exception as e:
        logger.error(f"[MarketRouter] ❌ 오류 발생: {type(e).__name__}: {str(e)}")
        # 에러 발생 시에도 캐시된 데이터가 있으면 반환
        cached_result = await cache_get_json(redis, cache_key)
        if cached_result:
            logger.info("[MarketRouter] 에러 발생, 캐시된 데이터 반환")
            return success(cached_result)
        raise


# ---------------------------
# 🌤️ 날씨 정보 조회
# ---------------------------
@router.get("/weather")
def get_weather(city: str = "Seoul"):
    from app.modules.market.kis_api import get_weather
    result = get_weather(city)
    if result is None:
        return success(None)
    return success(result)


# ---------------------------
# 📊 시장 개요 + 차트 데이터 조회 - 캐싱 적용
# ---------------------------
@router.get("/overview-with-chart")
async def get_market_overview_with_chart(redis: Redis = Depends(get_redis)):
    from app.modules.market.kis_api import get_market_overview, get_historical_data
    import time
    
    cache_key = generate_cache_key("market:overview-with-chart")
    
    try:
        # 캐시에서 조회
        cached_result = await cache_get_json(redis, cache_key)
        if cached_result:
            logger.info("[MarketRouter] ✅ 캐시에서 시장 개요+차트 반환")
            return success(cached_result)
        
        # 캐시에 없으면 API 호출
        logger.info("[MarketRouter] 캐시 미스, KIS API 호출 시작 (차트 포함)")
        
        # 기본 시장 개요 데이터
        overview = get_market_overview()
        
        # 차트 데이터 추가
        result = overview.copy()
        
        # 코스피 차트 데이터
        if result.get("kospi"):
            logger.info("[시장개요+차트] 코스피 차트 데이터 조회 시작...")
            from app.modules.market.kis_api import get_index_chart_data
            kospi_chart = get_index_chart_data("0001", 90)  # 참고 코드 기준: 0001
            if kospi_chart:
                result["kospi"]["chart_data"] = kospi_chart
                logger.info(f"[시장개요+차트] 코스피 차트 데이터 {len(kospi_chart)}개 추가됨")
            else:
                logger.warning("[시장개요+차트] 코스피 차트 데이터 조회 실패")
            time.sleep(0.3)
        
        # 코스닥 차트 데이터
        if result.get("kosdaq"):
            logger.info("[시장개요+차트] 코스닥 차트 데이터 조회 시작...")
            from app.modules.market.kis_api import get_index_chart_data
            kosdaq_chart = get_index_chart_data("1001", 90)  # 참고 코드 기준: 1001
            if kosdaq_chart:
                result["kosdaq"]["chart_data"] = kosdaq_chart
                logger.info(f"[시장개요+차트] 코스닥 차트 데이터 {len(kosdaq_chart)}개 추가됨")
            else:
                logger.warning("[시장개요+차트] 코스닥 차트 데이터 조회 실패")
            time.sleep(0.3)
        
        # 미국증시 차트 데이터 (S&P 500)
        if result.get("us_market"):
            logger.info("[시장개요+차트] 미국증시 차트 데이터 조회 시작...")
            us_chart = get_historical_data("N", "SPX", "D")  # 일봉 데이터
            if us_chart:
                result["us_market"]["chart_data"] = us_chart
                logger.info(f"[시장개요+차트] 미국증시 차트 데이터 {len(us_chart)}개 추가됨")
            else:
                logger.warning("[시장개요+차트] 미국증시 차트 데이터 조회 실패")
            time.sleep(0.3)  # API 호출 간격
        
        # 환율 차트 데이터
        if result.get("exchange_rate"):
            logger.info("[시장개요+차트] 환율 차트 데이터 조회 시작...")
            fx_chart = get_historical_data("X", "FX@KRW", "D")  # 일봉 데이터
            if fx_chart:
                result["exchange_rate"]["chart_data"] = fx_chart
                logger.info(f"[시장개요+차트] 환율 차트 데이터 {len(fx_chart)}개 추가됨")
            else:
                logger.warning("[시장개요+차트] 환율 차트 데이터 조회 실패")
        
        # 결과를 캐시에 저장
        await cache_set_json(redis, cache_key, result, ex=MARKET_CHART_CACHE_TTL)
        logger.info("[MarketRouter] ✅ 시장 개요+차트 조회 완료 (캐시 저장됨)")
        
        return success(result)
    except Exception as e:
        logger.error(f"[MarketRouter] ❌ 오류 발생: {type(e).__name__}: {str(e)}")
        # 에러 발생 시에도 캐시된 데이터가 있으면 반환
        cached_result = await cache_get_json(redis, cache_key)
        if cached_result:
            logger.info("[MarketRouter] 에러 발생, 캐시된 데이터 반환")
            return success(cached_result)
        raise