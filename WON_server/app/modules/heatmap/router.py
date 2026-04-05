# backend/app/modules/heatmap/router.py

import os
import json
import asyncio
import aiohttp
import pandas as pd
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from redis.asyncio import Redis

# 한국 시간대 (KST, UTC+9)
KST = timezone(timedelta(hours=9))

# backend/app/modules 내의 kis_api와 config를 import
from . import kis_api
from . import config # heatmap 모듈 내부의 config.py
from app.db.database import get_db
from app.db.redis_client import get_redis

# FastAPI APIRouter 인스턴스 생성
router = APIRouter(
    prefix="/heatmap", # 이 라우터의 모든 경로 앞에 /heatmap이 붙습니다. (예: /heatmap/api)
    tags=["Heatmap"],
)

# --- 2. Redis 키 상수 ---
REDIS_KEY_STOCK_LIST = "heatmap:stock_list"  # 종목 목록 (TTL: 24시간)
REDIS_KEY_HEATMAP_DATA = "heatmap:data:latest"  # 최신 히트맵 데이터 (TTL: 1시간)
REDIS_KEY_TIMESTAMP = "heatmap:data:timestamp"  # 마지막 업데이트 시간
REDIS_KEY_PROGRESS = "heatmap:progress"  # 진행률 정보
REDIS_KEY_HISTORY_PREFIX = "heatmap:history:"  # 히스토리 데이터 (날짜별)
REDIS_KEY_STOCK_PREFIX = "stock:"  # 종목별 캐싱
REDIS_KEY_STOCK_CLOSE_PREFIX = "stock:close:"  # 종목별 종가 (하루 TTL)
REDIS_KEY_PROGRESS_CHANNEL = "heatmap:progress:channel"  # 진행률 Pub/Sub 채널

# 메모리 캐싱 (하위 호환성 및 빠른 접근용)
cached_data = None
last_fetch_time = None
last_fetch_date = None  # 마지막 수집 날짜 (다음날 초기화 체크용)
reset_time_date = None  # 마지막 초기화 날짜 (8시 30분 초기화 체크용)
is_loading = False
loading_progress = {"current": 0, "total": 0}
# SSE 연결 관리
sse_connections: List[asyncio.Queue] = []

# 설정
MARKET_OPEN_HOUR = 9  # 장 시작 시간 (09:00)
MARKET_OPEN_MINUTE = 0
MARKET_CLOSE_HOUR = 15  # 장 마감 시간 (15:30)
MARKET_CLOSE_MINUTE = 30
DATA_STOP_HOUR = 15  # 데이터 수집 중단 시간 (15:40)
DATA_STOP_MINUTE = 40
RESET_HOUR = 8  # 데이터 초기화 시간 (08:30)
RESET_MINUTE = 30

# 병렬 처리 설정
MAX_CONCURRENT_REQUESTS = 20  # 동시 요청 수 제한
BATCH_SIZE = 50  # 배치 크기

# 실시간 업데이트 설정
REALTIME_UPDATE_INTERVAL = 30  # 현재가 실시간 업데이트 간격 (초)
CLOSE_PRICE_UPDATE_INTERVAL = 60 * 60  # 종가 업데이트 간격 (1시간, 하루에 여러 번 체크)

# --- 3. Redis 헬퍼 함수 ---
async def get_stock_list_from_redis(redis: Redis) -> Optional[Dict[str, str]]:
    """Redis에서 종목 목록 조회 (캐시된 경우)"""
    try:
        cached = await redis.get(REDIS_KEY_STOCK_LIST)
        if cached:
            return json.loads(cached)
    except Exception as e:
        print(f"Redis 종목 목록 조회 오류: {e}")
    return None

async def save_stock_list_to_redis(redis: Redis, stock_dict: Dict[str, str]):
    """종목 목록을 Redis에 저장 (TTL: 24시간)"""
    try:
        await redis.setex(
            REDIS_KEY_STOCK_LIST,
            24 * 60 * 60,  # 24시간
            json.dumps(stock_dict)
        )
    except Exception as e:
        print(f"Redis 종목 목록 저장 오류: {e}")

async def get_heatmap_data_from_redis(redis: Redis) -> Optional[List[Dict]]:
    """Redis에서 히트맵 데이터 조회"""
    try:
        cached = await redis.get(REDIS_KEY_HEATMAP_DATA)
        if cached:
            return json.loads(cached)
    except Exception as e:
        print(f"Redis 히트맵 데이터 조회 오류: {e}")
    return None

async def save_heatmap_data_to_redis(redis: Redis, data: List[Dict], timestamp: datetime):
    """히트맵 데이터를 Redis에 저장 (TTL: 1시간)"""
    try:
        await redis.setex(
            REDIS_KEY_HEATMAP_DATA,
            3600,  # 1시간
            json.dumps(data)
        )
        await redis.setex(
            REDIS_KEY_TIMESTAMP,
            3600,
            timestamp.isoformat()
        )
        # 히스토리에도 저장 (30일 보관)
        history_key = f"{REDIS_KEY_HISTORY_PREFIX}{timestamp.strftime('%Y%m%d')}"
        await redis.setex(
            history_key,
            30 * 24 * 60 * 60,  # 30일
            json.dumps({
                "data": data,
                "timestamp": timestamp.isoformat()
            })
        )
    except Exception as e:
        print(f"Redis 히트맵 데이터 저장 오류: {e}")

async def get_stock_from_redis(redis: Redis, symbol: str) -> Optional[Dict]:
    """Redis에서 종목별 캐시 조회"""
    try:
        price_key = f"{REDIS_KEY_STOCK_PREFIX}{symbol}:price"
        cached = await redis.get(price_key)
        if cached:
            return json.loads(cached)
    except Exception as e:
        print(f"Redis 종목 캐시 조회 오류: {symbol}, {e}")
    return None

async def save_stock_to_redis(redis: Redis, symbol: str, stock_data: Dict, ttl: int = 60):
    """종목 데이터를 Redis에 저장 (기본 TTL: 1분)"""
    try:
        price_key = f"{REDIS_KEY_STOCK_PREFIX}{symbol}:price"
        await redis.setex(
            price_key,
            ttl,
            json.dumps(stock_data)
        )
    except Exception as e:
        print(f"Redis 종목 캐시 저장 오류: {symbol}, {e}")

async def get_close_price_from_redis(redis: Redis, symbol: str) -> Optional[float]:
    """Redis에서 종목의 종가 조회"""
    try:
        close_key = f"{REDIS_KEY_STOCK_CLOSE_PREFIX}{symbol}"
        cached = await redis.get(close_key)
        if cached:
            return float(cached)
    except Exception as e:
        print(f"Redis 종가 조회 오류: {symbol}, {e}")
    return None

async def save_close_price_to_redis(redis: Redis, symbol: str, close_price: float):
    """종목의 종가를 Redis에 저장 (하루 TTL)"""
    try:
        close_key = f"{REDIS_KEY_STOCK_CLOSE_PREFIX}{symbol}"
        # 하루 TTL (24시간)
        await redis.setex(
            close_key,
            24 * 60 * 60,
            str(close_price)
        )
    except Exception as e:
        print(f"Redis 종가 저장 오류: {symbol}, {e}")

async def get_current_price_only(symbol: str, access_token: str, session: aiohttp.ClientSession) -> Optional[Dict]:
    """현재가만 조회 (전일 대비 등락률 포함)"""
    url = f"{config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-price"
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": config.APP_KEY,
        "appsecret": config.APP_SECRET,
        "tr_id": "FHKST01010100"
    }
    symbol_6_digit = symbol.zfill(6)
    params = {"fid_cond_mrkt_div_code": "J", "fid_input_iscd": symbol_6_digit}
    
    data = await kis_api.fetch_with_retry(session, url, headers, params)
    
    if not data:
        return None
    
    try:
        output = data.get('output', {})
        
        market_cap = int(output.get('hts_avls', 0)) * 100_000_000
        sector_name = output.get('bstp_kor_isnm', 'N/A')
        price_str = str(output.get('stck_prpr', '0')).replace(',', '')
        current_price = int(price_str) if price_str.isdigit() else 0
        # API에서 제공하는 전일 대비 등락률 (prdy_ctrt)
        api_change_rate = float(output.get('prdy_ctrt', 0.0))
        
        return {
            "symbol": symbol_6_digit,
            "sector": sector_name,
            "market_cap": market_cap,
            "price": current_price,
            "api_change_rate": api_change_rate  # API에서 제공하는 전일 대비 등락률
        }
    except Exception:
        return None

async def save_progress_to_redis(redis: Redis, current: int, total: int, is_loading: bool):
    """진행률을 Redis에 저장 및 Pub/Sub 브로드캐스트"""
    try:
        progress_data = {
            "current": current,
            "total": total,
            "is_loading": is_loading,
            "timestamp": datetime.now(KST).isoformat()
        }
        # Redis에 저장 (5분 TTL)
        await redis.setex(
            REDIS_KEY_PROGRESS,
            300,  # 5분
            json.dumps(progress_data)
        )
        # Pub/Sub으로 브로드캐스트
        await redis.publish(
            REDIS_KEY_PROGRESS_CHANNEL,
            json.dumps(progress_data)
        )
    except Exception as e:
        print(f"Redis 진행률 저장 오류: {e}")

# --- 4. SSE 진행률 브로드캐스트 (Redis Pub/Sub과 함께) ---
async def broadcast_progress(current: int, total: int, is_loading: bool = True, redis: Optional[Redis] = None):
    """SSE 연결된 클라이언트들에게 진행률을 브로드캐스트 (Redis Pub/Sub도 함께)"""
    message = json.dumps({
        "type": "progress",
        "current": current,
        "total": total,
        "is_loading": is_loading
    })
    
    # Redis에 저장 및 Pub/Sub 브로드캐스트
    if redis:
        await save_progress_to_redis(redis, current, total, is_loading)
    
    # SSE 연결된 클라이언트들에게도 전송
    disconnected = []
    for queue in sse_connections:
        try:
            await queue.put(f"data: {message}\n\n")
        except Exception:
            disconnected.append(queue)
    
    # 연결이 끊어진 큐 제거
    for queue in disconnected:
        if queue in sse_connections:
            sse_connections.remove(queue)

# --- 5. 종가 수집 함수 (하루에 한 번) ---
async def fetch_close_prices(
    stock_dict: Dict[str, str],
    access_token: str,
    redis: Optional[Redis] = None
) -> Dict[str, float]:
    """
    모든 종목의 종가를 수집하여 Redis에 저장합니다.
    하루에 한 번만 실행됩니다.
    
    Returns:
        symbol -> close_price 딕셔너리
    """
    close_prices = {}
    
    if not redis:
        return close_prices
    
    print(f"📊 종가 수집 시작 (총 {len(stock_dict)}개 종목)")
    
    timeout = aiohttp.ClientTimeout(total=30)
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    
    async def fetch_single_close_price(symbol: str, name: str):
        """단일 종목의 전일 종가 조회"""
        async with semaphore:
            try:
                # Redis에서 먼저 확인
                cached_close = await get_close_price_from_redis(redis, symbol)
                if cached_close:
                    return symbol, cached_close
                
                # 일봉 데이터에서 전일 종가 추출
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    history_data = await kis_api.get_stock_history_async(symbol, access_token, session)
                    
                    if history_data and len(history_data) > 0:
                        # 전일 종가 추출
                        # 일봉 API는 최신 데이터가 첫 번째로 옴
                        # 장 중: 첫 번째 = 전일 종가 (오늘 종가가 아직 없음)
                        # 장 마감 후: 첫 번째 = 오늘 종가, 두 번째 = 전일 종가
                        now = datetime.now(KST)
                        is_after_market_close = (now.hour > MARKET_CLOSE_HOUR or 
                                                (now.hour == MARKET_CLOSE_HOUR and now.minute >= MARKET_CLOSE_MINUTE))
                        
                        if is_after_market_close and len(history_data) > 1:
                            # 장 마감 후: 두 번째가 전일 종가
                            close_price = float(history_data[1])
                        else:
                            # 장 중: 첫 번째가 전일 종가
                            close_price = float(history_data[0])
                        
                        # 전일 종가를 Redis에 저장
                        await save_close_price_to_redis(redis, symbol, close_price)
                        return symbol, close_price
            except Exception as e:
                print(f"  [종가 수집 오류] {name}({symbol}): {e}")
            return None, None
    
    # 병렬 처리
    tasks = [fetch_single_close_price(symbol, name) for symbol, name in stock_dict.items()]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    for result in results:
        if isinstance(result, Exception):
            continue
        symbol, close_price = result
        if symbol and close_price:
            close_prices[symbol] = close_price
    
    print(f"✅ 종가 수집 완료: {len(close_prices)}개 종목")
    return close_prices

# --- 6. 실시간 현재가 업데이트 함수 ---
async def update_realtime_prices(
    stock_dict: Dict[str, str],
    access_token: str,
    redis: Optional[Redis] = None
) -> List[Dict]:
    """
    현재가만 실시간으로 조회하여 등락률을 계산합니다.
    종가는 Redis에서 가져옵니다.
    """
    all_stock_data = []
    
    if not redis:
        return all_stock_data
    
    print(f"⚡ 실시간 현재가 업데이트 시작 (총 {len(stock_dict)}개 종목)")
    
    timeout = aiohttp.ClientTimeout(total=30)
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    
    async def fetch_realtime_price(symbol: str, name: str):
        """단일 종목의 실시간 현재가 조회 및 등락률 계산"""
        async with semaphore:
            try:
                # Redis에서 종가 가져오기
                close_price = await get_close_price_from_redis(redis, symbol)
                
                # 현재가만 조회
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    current_data = await get_current_price_only(symbol, access_token, session)
                    
                    if not current_data:
                        return None
                    
                    current_price = current_data['price']
                    
                    # 종가가 없으면 일봉에서 전일 종가 가져오기
                    if not close_price:
                        history_data = await kis_api.get_stock_history_async(symbol, access_token, session)
                        if history_data and len(history_data) > 0:
                            # 전일 종가 추출
                            now = datetime.now(KST)
                            today_str = now.strftime('%Y%m%d')
                            
                            # 일봉 데이터가 딕셔너리 리스트인 경우 (날짜 정보 포함)
                            if isinstance(history_data[0], dict):
                                # 오늘 날짜가 아닌 첫 번째 데이터가 전일 종가
                                for day_info in history_data:
                                    if day_info.get('date') != today_str:
                                        close_price = float(day_info.get('close_price', 0))
                                        if close_price > 0:
                                            break
                                # 오늘이 아닌 데이터가 없으면 첫 번째 사용
                                if not close_price and len(history_data) > 0:
                                    close_price = float(history_data[0].get('close_price', 0))
                                
                                # Redis에 저장
                                if redis and close_price > 0:
                                    await save_close_price_to_redis(redis, symbol, close_price)
                                    # 일봉 데이터를 리스트 형태로 변환하여 저장
                                    history_prices = [d.get('close_price', 0) for d in history_data if isinstance(d, dict)]
                                    history_key = f"{REDIS_KEY_STOCK_PREFIX}{symbol}:history"
                                    await redis.setex(history_key, 24 * 60 * 60, json.dumps(history_prices))
                            else:
                                # 일봉 데이터가 리스트인 경우 (하위 호환)
                                is_after_market_close = (now.hour > MARKET_CLOSE_HOUR or 
                                                        (now.hour == MARKET_CLOSE_HOUR and now.minute >= MARKET_CLOSE_MINUTE))
                                
                                if is_after_market_close and len(history_data) > 1:
                                    close_price = float(history_data[1])  # 어제 종가
                                else:
                                    close_price = float(history_data[0])  # 어제 종가 (장 중)
                                
                                # Redis에 저장
                                if redis and close_price > 0:
                                    await save_close_price_to_redis(redis, symbol, close_price)
                                    history_key = f"{REDIS_KEY_STOCK_PREFIX}{symbol}:history"
                                    await redis.setex(history_key, 24 * 60 * 60, json.dumps(history_data))
                        else:
                            # 일봉도 없으면 API에서 제공하는 등락률 사용 (하위 호환)
                            stock_data = await kis_api.get_stock_price_async(symbol, access_token, session)
                            if stock_data:
                                stock_data['name'] = name
                                stock_data['history'] = []
                            return stock_data
                    
                    # 일봉 데이터는 Redis에서 가져오거나 캐시 사용
                    history_data = None
                    history_key = f"{REDIS_KEY_STOCK_PREFIX}{symbol}:history"
                    try:
                        cached_history = await redis.get(history_key)
                        if cached_history:
                            history_data = json.loads(cached_history)
                    except Exception:
                        pass
                    
                    # 일봉이 없으면 조회
                    if not history_data:
                        history_data = await kis_api.get_stock_history_async(symbol, access_token, session)
                        if history_data and redis:
                            # 일봉 데이터를 리스트 형태로 변환하여 저장
                            if isinstance(history_data[0], dict):
                                history_prices = [d.get('close_price', 0) for d in history_data if isinstance(d, dict)]
                            else:
                                history_prices = history_data
                            await redis.setex(history_key, 24 * 60 * 60, json.dumps(history_prices))
                    
                    # 등락률: API에서 제공하는 prdy_ctrt 사용
                    change_rate = current_data.get('api_change_rate', 0.0)
                    
                    stock_data = {
                        "symbol": current_data['symbol'],
                        "name": name,
                        "sector": current_data['sector'],
                        "market_cap": current_data['market_cap'],
                        "price": current_price,
                        "change_rate": round(change_rate, 2),
                        "history": history_data if history_data is not None else []
                    }
                    
                    return stock_data
                    
            except Exception:
                return None
    
    # 배치 단위로 처리
    stock_items = list(stock_dict.items())
    for batch_start in range(0, len(stock_items), BATCH_SIZE):
        batch_end = min(batch_start + BATCH_SIZE, len(stock_items))
        batch = stock_items[batch_start:batch_end]
        
        tasks = [fetch_realtime_price(symbol, name) for symbol, name in batch]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                continue
            if result:
                all_stock_data.append(result)
        
        # 진행률 업데이트
        await broadcast_progress(batch_end, len(stock_items), is_loading=True, redis=redis)
    
    print(f"✅ 실시간 현재가 업데이트 완료: {len(all_stock_data)}개 종목")
    return all_stock_data

# --- 7. 단일 종목 데이터 가져오기 (전체 데이터 - 초기 수집용) ---
async def fetch_single_stock(
    symbol: str,
    name: str,
    access_token: str,
    session: aiohttp.ClientSession,
    semaphore: asyncio.Semaphore,
    redis: Optional[Redis] = None,
    use_incremental: bool = False
) -> Optional[Dict]:
    """
    단일 종목의 전체 데이터를 가져옵니다. (초기 수집용)
    등락률은 API에서 제공하는 prdy_ctrt를 사용합니다.
    실시간 업데이트에는 update_realtime_prices를 사용하세요.
    """
    async with semaphore:
        try:
            # 현재가 조회 (등락률 포함)
            stock_data = await kis_api.get_stock_price_async(symbol, access_token, session)
            
            if not stock_data:
                return None
            
            # 일봉 조회
            history_data = await kis_api.get_stock_history_async(symbol, access_token, session)
            
            stock_data['name'] = name
            stock_data['history'] = history_data if history_data is not None else []
            
            # 전일 종가 추출 (Redis 저장용, 등락률 계산에는 사용하지 않음)
            if history_data and len(history_data) > 0 and redis:
                # 전일 종가 추출
                now = datetime.now(KST)
                today_str = now.strftime('%Y%m%d')
                close_price = None
                
                # 일봉 데이터가 딕셔너리 리스트인 경우 (날짜 정보 포함)
                if isinstance(history_data[0], dict):
                    # 오늘 날짜가 아닌 첫 번째 데이터가 전일 종가
                    for day_info in history_data:
                        day_date = day_info.get('date', '')
                        if day_date and day_date != today_str:
                            close_price = float(day_info.get('close_price', 0))
                            if close_price > 0:
                                break
                    # 오늘이 아닌 데이터가 없으면 첫 번째 사용
                    if not close_price and len(history_data) > 0:
                        close_price = float(history_data[0].get('close_price', 0))
                else:
                    # 일봉 데이터가 리스트인 경우 (하위 호환)
                    # 장 중: 첫 번째가 어제 종가 (오늘 종가가 아직 없음)
                    # 장 마감 후: 첫 번째가 오늘 종가, 두 번째가 어제 종가
                    is_after_market_close = (now.hour > MARKET_CLOSE_HOUR or 
                                            (now.hour == MARKET_CLOSE_HOUR and now.minute >= MARKET_CLOSE_MINUTE))
                    
                    if is_after_market_close and len(history_data) > 1:
                        close_price = float(history_data[1])  # 어제 종가
                    else:
                        close_price = float(history_data[0])  # 어제 종가 (장 중)
                
                # 종가를 Redis에 저장 (참고용)
                if close_price and close_price > 0:
                    await save_close_price_to_redis(redis, symbol, close_price)
                    # 일봉도 Redis에 저장 (리스트 형태로 변환)
                    if isinstance(history_data[0], dict):
                        history_prices = [d.get('close_price', 0) for d in history_data if isinstance(d, dict)]
                    else:
                        history_prices = history_data
                    history_key = f"{REDIS_KEY_STOCK_PREFIX}{symbol}:history"
                    await redis.setex(history_key, 24 * 60 * 60, json.dumps(history_prices))
            
            # 등락률은 API에서 제공하는 값 사용 (이미 stock_data에 포함됨)
            # 별도 계산 없이 그대로 사용
            
            return stock_data
            
        except Exception:
            return None

# --- 6. 데이터 로딩 및 캐싱 로직 (병렬 처리 + 증분 업데이트 + Redis) ---
async def fetch_and_cache_data(use_incremental: bool = False, redis: Optional[Redis] = None):
    """
    KIS API에서 데이터를 가져와 캐시합니다.
    병렬 처리, 증분 업데이트, Redis 캐싱을 지원합니다.
    
    Args:
        use_incremental: 증분 업데이트 사용 여부 (기본값: False)
        redis: Redis 클라이언트 (선택)
    """
    global cached_data, last_fetch_time, is_loading, loading_progress

    is_loading = True
    loading_progress = {"current": 0, "total": 0}

    print(f"🛠️ Heatmap: 데이터 캐시 갱신 시작 (증분 업데이트: {use_incremental}, Redis: {redis is not None})")

    # 1. .env에서 로드한 토큰 확인
    if not config.ACCESS_TOKEN:
        print("❌ Heatmap: 토큰이 없습니다. .env 파일에 KIS_ACCESS_TOKEN을 설정하세요.")
        is_loading = False
        return

    # 2. 종목 목록 조회 (Redis 캐싱)
    stock_dict = None
    if redis:
        stock_dict = await get_stock_list_from_redis(redis)
        if stock_dict:
            print(f"Heatmap: Redis에서 종목 목록 로드 성공. 총 {len(stock_dict)}개 확인.")
    
    # Redis에 없으면 DB에서 조회
    if not stock_dict:
        try:
            db = next(get_db())
            result = db.execute(
                text("SELECT asset_code, asset_name FROM asset_info WHERE asset_type = 'ST'")
            ).fetchall()

            stock_dict = {row[0]: row[1] for row in result}
            loading_progress["total"] = len(stock_dict)
            print(f"Heatmap: DB에서 주식 종목 로드 성공. 총 {len(stock_dict)}개 확인.")
            
            # Redis에 저장 (24시간 TTL)
            if redis:
                await save_stock_list_to_redis(redis, stock_dict)
                print(f"Heatmap: 종목 목록을 Redis에 저장 완료.")

        except Exception as e:
            print(f"❌ Heatmap: DB 로드 중 오류: {e}")
            is_loading = False
            return
        finally:
            if 'db' in locals():
                db.close()

    # 3. 병렬 처리로 주식 종목 조회
    all_stock_data = []
    stock_items = list(stock_dict.items())
    
    print(f"Heatmap: 주식 데이터 수집 시작 (총 {len(stock_items)}개, 병렬 처리, 배치 크기: {BATCH_SIZE})")

    # aiohttp 세션 생성
    timeout = aiohttp.ClientTimeout(total=30)
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    
    async with aiohttp.ClientSession(timeout=timeout) as session:
        # 배치 단위로 처리
        for batch_start in range(0, len(stock_items), BATCH_SIZE):
            batch_end = min(batch_start + BATCH_SIZE, len(stock_items))
            batch = stock_items[batch_start:batch_end]
            
            # 배치 내 병렬 처리
            tasks = [
                fetch_single_stock(
                    symbol, name, config.ACCESS_TOKEN, session, semaphore, redis, use_incremental
                )
                for symbol, name in batch
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 결과 처리 및 에러 집계
            batch_errors = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    symbol, name = batch[i]
                    batch_errors.append(f"{name}({symbol})")
                    continue
                
                if result:
                    all_stock_data.append(result)
            
            # 배치 단위로 에러 로그 출력 (개별 종목 로그 제거)
            if batch_errors:
                error_count = len(batch_errors)
                if error_count <= 5:
                    # 에러가 5개 이하면 상세 출력
                    print(f"  [Error] 배치 {batch_start//BATCH_SIZE + 1}: {', '.join(batch_errors)}")
                else:
                    # 에러가 많으면 요약만 출력
                    print(f"  [Error] 배치 {batch_start//BATCH_SIZE + 1}: {error_count}개 종목 실패 (예: {', '.join(batch_errors[:3])}...)")
            
            # 진행률 업데이트 및 브로드캐스트 (Redis 포함)
            loading_progress["current"] = batch_end
            await broadcast_progress(batch_end, len(stock_items), is_loading=True, redis=redis)
            
            # 진행률은 10% 단위로만 출력 (로그 감소)
            progress_percent = (batch_end * 100) // len(stock_items)
            if batch_end == len(stock_items) or progress_percent % 10 == 0:
                print(f"Heatmap: 진행률 {batch_end}/{len(stock_items)} ({progress_percent}%)")

    print(f"\n🎉 Heatmap: 통합 데이터 수집 완료! 총 {len(all_stock_data)}개의 종목 데이터.")

    cached_data = all_stock_data
    now = datetime.now(KST)  # 한국 시간으로 저장
    last_fetch_time = now
    last_fetch_date = now.date()  # 날짜만 저장 (다음날 체크용)
    is_loading = False
    loading_progress = {"current": len(all_stock_data), "total": len(stock_items)}
    
    # Redis에 히트맵 데이터 저장
    if redis:
        await save_heatmap_data_to_redis(redis, all_stock_data, now)
        print(f"Heatmap: 히트맵 데이터를 Redis에 저장 완료.")
    
    # 완료 메시지 브로드캐스트
    await broadcast_progress(len(all_stock_data), len(stock_items), is_loading=False, redis=redis)
    
    print(f"✅ Heatmap: 캐시 갱신 완료. {last_fetch_time.strftime('%Y-%m-%d %H:%M:%S')}")

    return cached_data

# --- 6. 백그라운드 태스크 관리 ---
background_task = None
initial_fetch_done = False  # 서버 시작 시 초기 데이터 수집 완료 여부
initial_fetch_done = False  # 서버 시작 시 초기 데이터 수집 완료 여부

def is_market_open():
    """정규 매매시간(평일 09:00 ~ 15:30)인지 확인"""
    now = datetime.now(KST)  # 한국 시간으로 확인

    # 주말 체크 (토요일=5, 일요일=6)
    if now.weekday() >= 5:
        return False

    # 장 시작 전 체크 (09:00 이전)
    if now.hour < MARKET_OPEN_HOUR:
        return False

    # 장 마감 후 체크 (15:30 이후)
    if now.hour > MARKET_CLOSE_HOUR:
        return False
    if now.hour == MARKET_CLOSE_HOUR and now.minute >= MARKET_CLOSE_MINUTE:
        return False

    return True

def should_collect_data():
    """데이터 수집을 해야 하는지 확인 (평일 09:00 ~ 15:40)"""
    now = datetime.now(KST)  # 한국 시간으로 확인

    # 주말 체크 (토요일=5, 일요일=6)
    if now.weekday() >= 5:
        return False

    # 장 시작 전 체크 (09:00 이전)
    if now.hour < MARKET_OPEN_HOUR:
        return False

    # 데이터 수집 중단 시간 체크 (15:40 이후)
    if now.hour > DATA_STOP_HOUR:
        return False
    if now.hour == DATA_STOP_HOUR and now.minute >= DATA_STOP_MINUTE:
        return False

    return True

def is_market_closed():
    """장 마감 시간(15:30) 이후인지 확인 (하위 호환성 유지)"""
    return not is_market_open()

def is_new_day():
    """다음날이 되었는지 확인 (날짜가 바뀌었는지)"""
    global last_fetch_date
    today = datetime.now(KST).date()  # 한국 시간으로 확인
    if last_fetch_date is None:
        return True
    return today > last_fetch_date

def should_reset_at_8_30():
    """평일 아침 8시 30분에 초기화해야 하는지 확인"""
    global reset_time_date
    now = datetime.now(KST)  # 한국 시간으로 확인
    
    # 주말이면 초기화하지 않음
    if now.weekday() >= 5:  # 토요일=5, 일요일=6
        return False
    
    # 8시 30분인지 확인
    if now.hour != RESET_HOUR or now.minute != RESET_MINUTE:
        return False
    
    # 오늘 이미 초기화했는지 확인
    today = now.date()
    if reset_time_date == today:
        return False
    
    return True

async def start_close_price_collection(redis: Optional[Redis] = None):
    """종가 수집 백그라운드 태스크 (하루에 한 번 또는 필요 시)"""
    global reset_time_date
    
    last_close_collection_date = None
    
    while True:
        now = datetime.now(KST)
        
        # 평일 아침 8시 30분에 종가 수집
        if should_reset_at_8_30():
            weekday_name = ["월", "화", "수", "목", "금", "토", "일"][now.weekday()]
            print(f"📊 Heatmap: 평일 아침 8시 30분 - 종가 수집 시작 ({now.strftime('%Y-%m-%d')} {weekday_name}요일)")
            
            # 종목 목록 가져오기
            stock_dict = await get_stock_list_from_redis(redis) if redis else None
            if not stock_dict:
                try:
                    db = next(get_db())
                    result = db.execute(
                        text("SELECT asset_code, asset_name FROM asset_info WHERE asset_type = 'ST'")
                    ).fetchall()
                    stock_dict = {row[0]: row[1] for row in result}
                    db.close()
                except Exception as e:
                    print(f"❌ 종가 수집: 종목 목록 조회 실패: {e}")
                    await asyncio.sleep(60)
                    continue
            
            # 종가 수집
            if stock_dict and config.ACCESS_TOKEN:
                await fetch_close_prices(stock_dict, config.ACCESS_TOKEN, redis)
                last_close_collection_date = now.date()
            
            reset_time_date = now.date()
            await asyncio.sleep(60)  # 1분 대기 후 다시 체크
        else:
            # 종가가 없으면 수집 (하루에 한 번)
            if redis and last_close_collection_date != now.date():
                # 종가가 있는지 확인
                test_symbol = "005930"  # 삼성전자로 테스트
                close_price = await get_close_price_from_redis(redis, test_symbol)
                
                if not close_price:
                    print(f"📊 Heatmap: 종가가 없어 종가 수집 시작...")
                    stock_dict = await get_stock_list_from_redis(redis)
                    if not stock_dict:
                        try:
                            db = next(get_db())
                            result = db.execute(
                                text("SELECT asset_code, asset_name FROM asset_info WHERE asset_type = 'ST'")
                            ).fetchall()
                            stock_dict = {row[0]: row[1] for row in result}
                            db.close()
                        except Exception:
                            stock_dict = {}
                    
                    if stock_dict and config.ACCESS_TOKEN:
                        await fetch_close_prices(stock_dict, config.ACCESS_TOKEN, redis)
                        last_close_collection_date = now.date()
            
            await asyncio.sleep(CLOSE_PRICE_UPDATE_INTERVAL)  # 1시간마다 체크

async def start_realtime_price_update(redis: Optional[Redis] = None):
    """실시간 현재가 업데이트 백그라운드 태스크 (30초마다)"""
    global cached_data, last_fetch_time, is_loading, initial_fetch_done
    
    # 서버 시작 시 초기 데이터 수집 (정규 매매시간과 무관하게)
    if not initial_fetch_done:
        print(f"🚀 Heatmap: 서버 시작 시 초기 데이터 수집을 시작합니다...")
        await fetch_and_cache_data(use_incremental=False, redis=redis)
        initial_fetch_done = True
        print(f"✅ Heatmap: 초기 데이터 수집 완료.")
    
    while True:
        now = datetime.now(KST)
        
        # 평일 아침 8시 30분에 데이터 초기화
        if should_reset_at_8_30():
            cached_data = []
            last_fetch_time = None
            is_loading = False
            
            if redis:
                try:
                    await redis.delete(REDIS_KEY_HEATMAP_DATA)
                    await redis.delete(REDIS_KEY_TIMESTAMP)
                    await redis.delete(REDIS_KEY_PROGRESS)
                except Exception:
                    pass
            
            await asyncio.sleep(60)
            continue
        
        # 데이터 수집 가능 시간인지 확인 (09:00 ~ 15:40)
        if not should_collect_data():
            await asyncio.sleep(REALTIME_UPDATE_INTERVAL)
            continue
        
        # 실시간 현재가 업데이트
        try:
            # 종목 목록 가져오기
            stock_dict = await get_stock_list_from_redis(redis) if redis else None
            if not stock_dict:
                try:
                    db = next(get_db())
                    result = db.execute(
                        text("SELECT asset_code, asset_name FROM asset_info WHERE asset_type = 'ST'")
                    ).fetchall()
                    stock_dict = {row[0]: row[1] for row in result}
                    db.close()
                except Exception:
                    stock_dict = {}
            
            if stock_dict and config.ACCESS_TOKEN:
                import time
                update_start = time.time()
                
                is_loading = True
                all_stock_data = await update_realtime_prices(stock_dict, config.ACCESS_TOKEN, redis)
                
                update_end = time.time()
                update_duration = update_end - update_start
                
                cached_data = all_stock_data
                last_fetch_time = now
                
                # Redis에 저장
                if redis:
                    await save_heatmap_data_to_redis(redis, all_stock_data, now)
                
                is_loading = False
                await broadcast_progress(len(all_stock_data), len(stock_dict), is_loading=False, redis=redis)
                
                print(f"⚡ 실시간 업데이트 완료: {len(all_stock_data)}개 종목 ({now.strftime('%H:%M:%S')}) | 소요 시간: {update_duration:.1f}초")
        
        except Exception as e:
            print(f"❌ 실시간 업데이트 오류: {e}")
            is_loading = False
        
        # 30초 대기
        await asyncio.sleep(REALTIME_UPDATE_INTERVAL)

async def start_heatmap_background():
    """서버 시작 시 호출 - 백그라운드에서 데이터 로드 시작"""
    global background_task
    print("🚀 Heatmap 모듈: 백그라운드 데이터 로드 시작...")
    
    # Redis 연결 가져오기
    redis = None
    try:
        redis_gen = get_redis()
        redis = await redis_gen.__anext__()
    except Exception as e:
        print(f"⚠️ Heatmap: Redis 연결 실패 (메모리 캐싱만 사용): {e}")
    
    # 두 개의 백그라운드 태스크 시작
    # 1. 종가 수집 태스크 (하루에 한 번)
    # 2. 실시간 현재가 업데이트 태스크 (30초마다)
    close_price_task = asyncio.create_task(start_close_price_collection(redis=redis))
    realtime_task = asyncio.create_task(start_realtime_price_update(redis=redis))
    
    background_task = asyncio.gather(close_price_task, realtime_task)
    print("✅ Heatmap 모듈: 백그라운드 태스크 시작 완료 (종가 수집 + 실시간 업데이트)")

async def shutdown_heatmap_background():
    """서버 종료 시 호출"""
    global background_task
    if background_task:
        print("👋 Heatmap 모듈: 백그라운드 태스크 중지...")
        background_task.cancel()
        try:
            await background_task
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"백그라운드 태스크 종료 중 오류: {e}")
        print("✅ Heatmap 모듈: 백그라운드 태스크 중지 완료.")

# --- 5. 헬퍼 함수 ---
def get_kst_time(dt):
    """datetime을 한국 시간(KST)으로 변환"""
    if dt is None:
        return None
    # datetime이 timezone 정보가 없으면 한국 시간으로 가정하고 추가
    if dt.tzinfo is None:
        kst_dt = dt.replace(tzinfo=KST)
    else:
        # UTC 시간이면 한국 시간으로 변환
        kst_dt = dt.astimezone(KST)
    return kst_dt.isoformat()

def get_latest_data_time_for_display(actual_last_time):
    """정규 매매시간이 아닐 때 표시할 최신 데이터 시간 계산
    일반적인 로직:
    1. 실제 마지막 데이터 수집 시간이 있으면 그것을 우선 사용
    2. 정규 매매시간이 아닐 때는 해당 일자의 마지막 거래 시간(15:30)을 기준으로 표시
    3. 주말이면 가장 최근 평일(금요일)의 15:30 표시
    
    Args:
        actual_last_time: 실제 마지막 데이터 수집 시간 (datetime)
    
    Returns:
        표시할 시간 (datetime)
    """
    now = datetime.now(KST)
    weekday = now.weekday()  # 0=월요일, 4=금요일, 5=토요일, 6=일요일
    
    # 실제 마지막 수집 시간이 있으면 그것을 기준으로 사용
    if actual_last_time:
        last_date = actual_last_time.date()
        last_weekday = actual_last_time.weekday()
        
        # 마지막 수집 시간이 오늘이고 정규 매매시간 내라면 그대로 사용
        if last_date == now.date() and is_market_open_at_time(actual_last_time):
            return actual_last_time
        
        # 마지막 수집 시간이 평일 15:30 이후라면 그대로 사용
        if last_weekday < 5 and actual_last_time.hour >= 15 and actual_last_time.minute >= 30:
            return actual_last_time.replace(hour=15, minute=30, second=0, microsecond=0)
    
    # 주말이면 가장 최근 금요일 15:30
    if weekday >= 5:  # 토요일(5) 또는 일요일(6)
        days_back = weekday - 4  # 토요일=1일 전, 일요일=2일 전
        friday = now - timedelta(days=days_back)
        return friday.replace(hour=15, minute=30, second=0, microsecond=0)
    
    # 평일이면 해당 일자 15:30
    # 아직 15:30이 지나지 않았으면 전날 15:30
    if now.hour < 15 or (now.hour == 15 and now.minute < 30):
        prev_day = now - timedelta(days=1)
        prev_weekday = prev_day.weekday()
        # 전날이 주말이면 금요일로
        if prev_weekday >= 5:
            days_to_friday = prev_weekday - 4
            prev_day = prev_day - timedelta(days=days_to_friday)
        return prev_day.replace(hour=15, minute=30, second=0, microsecond=0)
    else:
        # 이미 15:30이 지났으면 오늘 15:30
        return now.replace(hour=15, minute=30, second=0, microsecond=0)

def is_market_open_at_time(dt):
    """특정 시간이 정규 매매시간인지 확인"""
    weekday = dt.weekday()
    if weekday >= 5:  # 주말
        return False
    hour = dt.hour
    minute = dt.minute
    if hour < 9:
        return False
    if hour > 15 or (hour == 15 and minute >= 30):
        return False
    return True

# --- 7. API 엔드포인트 ---
@router.get("/api")
async def get_heatmap_data_endpoint(redis: Redis = Depends(get_redis)):
    """
    DB의 주식 종목(asset_type='ST') 히트맵 데이터를 반환합니다.
    Redis 캐시를 우선 조회하고, 없으면 메모리 캐시를 사용합니다.
    백그라운드에서 3분마다 자동으로 갱신됩니다 (5분 단위 표시를 위해 2분 앞서 수집).
    """
    global cached_data, last_fetch_time, is_loading, loading_progress

    # 정규 매매시간 여부 확인 (표시용)
    market_open = is_market_open()
    
    # Redis에서 먼저 조회
    redis_data = None
    try:
        redis_data = await get_heatmap_data_from_redis(redis)
        if redis_data:
            # Redis에서 타임스탬프도 가져오기
            timestamp_str = await redis.get(REDIS_KEY_TIMESTAMP)
            if timestamp_str:
                last_fetch_time = datetime.fromisoformat(timestamp_str)
    except Exception as e:
        print(f"Redis 조회 오류 (메모리 캐시 사용): {e}")
    
    # Redis에 데이터가 있으면 사용
    if redis_data:
        cached_data = redis_data  # 메모리 캐시도 업데이트
    
    # 빈 배열인 경우 (8시 30분 초기화 후) 빈 데이터 반환
    if cached_data is not None and len(cached_data) == 0:
        return {
            "data": [],
            "market_closed": not market_open,
            "last_updated": None
        }
    
    if cached_data is None:
        if is_loading:
            # 로딩 중일 때 진행률 정보 반환
            raise HTTPException(
                status_code=503,
                detail={
                    "message": "히트맵 구성중입니다...",
                    "progress": loading_progress
                }
            )
        else:
            raise HTTPException(status_code=503, detail="히트맵 데이터를 불러오는 중 오류가 발생했습니다.")

    # 정규 매매시간이 아닐 때는 해당 일자의 최신 데이터 시간으로 표시
    if not market_open:
        # 일반적인 로직: 실제 마지막 수집 시간을 기준으로 해당 일자의 마지막 거래 시간 계산
        display_time = get_latest_data_time_for_display(last_fetch_time)
    else:
        # 정규 매매시간 중에는 실제 마지막 업데이트 시간 사용
        display_time = last_fetch_time
    
    return {
        "data": cached_data,
        "market_closed": not market_open,  # 정규 매매시간이 아니면 True
        "last_updated": get_kst_time(display_time)
    }

@router.get("/progress")
async def get_loading_progress(redis: Redis = Depends(get_redis)):
    """히트맵 로딩 진행률을 반환합니다. (Redis 우선 조회)"""
    global is_loading, loading_progress, cached_data
    
    # Redis에서 진행률 조회
    try:
        cached_progress = await redis.get(REDIS_KEY_PROGRESS)
        if cached_progress:
            cached = json.loads(cached_progress)
            return {
                "is_loading": cached.get("is_loading", is_loading),
                "progress": {
                    "current": cached.get("current", 0),
                    "total": cached.get("total", 0)
                },
                "has_data": cached_data is not None
            }
    except Exception:
        pass
    
    # Redis에 없으면 메모리 캐시 사용
    return {
        "is_loading": is_loading,
        "progress": loading_progress,
        "has_data": cached_data is not None
    }

@router.get("/history/{date}")
async def get_heatmap_history(date: str, redis: Redis = Depends(get_redis)):
    """
    특정 날짜의 히트맵 히스토리 데이터를 조회합니다.
    
    Args:
        date: 날짜 (YYYYMMDD 형식, 예: 20251202)
    """
    try:
        # 날짜 형식 검증
        datetime.strptime(date, "%Y%m%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="날짜 형식이 올바르지 않습니다. YYYYMMDD 형식을 사용하세요.")
    
    history_key = f"{REDIS_KEY_HISTORY_PREFIX}{date}"
    
    try:
        cached = await redis.get(history_key)
        if cached:
            return json.loads(cached)
        else:
            raise HTTPException(status_code=404, detail=f"{date} 날짜의 히스토리 데이터가 없습니다.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"히스토리 조회 중 오류: {str(e)}")

@router.get("/progress/stream")
async def stream_progress(redis: Redis = Depends(get_redis)):
    """
    Server-Sent Events (SSE)를 사용하여 실시간 진행률을 스트리밍합니다.
    Redis Pub/Sub과 메모리 큐를 모두 사용하여 실시간으로 진행률을 받을 수 있습니다.
    """
    async def event_generator():
        queue = asyncio.Queue()
        sse_connections.append(queue)
        pubsub = None
        
        try:
            # Redis에서 초기 진행률 조회
            initial_data = {
                "type": "progress",
                "current": loading_progress.get("current", 0),
                "total": loading_progress.get("total", 0),
                "is_loading": is_loading
            }
            
            try:
                cached_progress = await redis.get(REDIS_KEY_PROGRESS)
                if cached_progress:
                    cached = json.loads(cached_progress)
                    initial_data = {
                        "type": "progress",
                        "current": cached.get("current", 0),
                        "total": cached.get("total", 0),
                        "is_loading": cached.get("is_loading", False)
                    }
            except Exception:
                pass
            
            yield f"data: {json.dumps(initial_data)}\n\n"
            
            # Redis Pub/Sub 구독 시작
            try:
                pubsub = redis.pubsub()
                await pubsub.subscribe(REDIS_KEY_PROGRESS_CHANNEL)
            except Exception as e:
                print(f"Redis Pub/Sub 구독 실패 (메모리 큐만 사용): {e}")
                pubsub = None
            
            # 연결 유지 및 메시지 전송
            while True:
                try:
                    # Redis Pub/Sub에서 메시지 수신 (1초 타임아웃)
                    if pubsub:
                        try:
                            message = await asyncio.wait_for(
                                pubsub.get_message(timeout=1.0),
                                timeout=1.0
                            )
                            if message and message.get('type') == 'message':
                                data = json.loads(message['data'])
                                yield f"data: {json.dumps(data)}\n\n"
                                continue
                        except asyncio.TimeoutError:
                            pass
                        except Exception:
                            pass
                    
                    # 메모리 큐에서 메시지 가져오기 (타임아웃: 30초)
                    try:
                        message = await asyncio.wait_for(queue.get(), timeout=30.0)
                        yield message
                    except asyncio.TimeoutError:
                        # Keep-alive 메시지
                        yield ": keepalive\n\n"
                        
                except Exception as e:
                    print(f"SSE 스트리밍 오류: {e}")
                    break
        finally:
            # 연결 종료 시 정리
            if queue in sse_connections:
                sse_connections.remove(queue)
            if pubsub:
                try:
                    await pubsub.unsubscribe(REDIS_KEY_PROGRESS_CHANNEL)
                    await pubsub.close()
                except Exception:
                    pass
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Nginx 버퍼링 비활성화
        }
    )