import requests
import asyncio
import aiohttp
from typing import Optional, Dict, List
from . import config

# --- (토큰 발급 함수) ---
def get_access_token():
    """한투 API 접근 토큰을 발급받습니다."""
    url = f"{config.BASE_URL}/oauth2/tokenP"
    headers = {"content-type": "application/json"}
    data = {
        "grant_type": "client_credentials",
        "appkey": config.APP_KEY,
        "appsecret": config.APP_SECRET
    }
    try:
        res = requests.post(url, json=data)
        res.raise_for_status()
        token = res.json().get("access_token")
        if not token:
            raise ValueError("토큰 발급에 실패했습니다. 응답을 확인하세요.")
        print("✅ 새로운 접근 토큰 발급 성공")
        return token
    except requests.exceptions.RequestException as e:
        print(f"❌ 토큰 발급 요청 중 오류: {e}")
        return None
    except Exception as e:
        print(f"❌ 토큰 발급 중 알 수 없는 오류: {e}")
        return None

# --- (재시도 로직이 포함된 비동기 함수들) ---
async def fetch_with_retry(
    session: aiohttp.ClientSession,
    url: str,
    headers: Dict,
    params: Optional[Dict] = None,
    max_retries: int = 3,
    initial_delay: float = 1.0
) -> Optional[Dict]:
    """
    지수 백오프를 사용한 재시도 로직이 포함된 HTTP 요청
    
    Args:
        session: aiohttp 세션
        url: 요청 URL
        headers: 요청 헤더
        params: 요청 파라미터
        max_retries: 최대 재시도 횟수
        initial_delay: 초기 지연 시간 (초)
    
    Returns:
        응답 JSON 데이터 또는 None
    """
    for attempt in range(max_retries):
        try:
            async with session.get(url, headers=headers, params=params) as response:
                response.raise_for_status()
                data = await response.json()
                
                if data.get('rt_cd') != '0':
                    error_msg = data.get('msg1', 'Unknown error')
                    if attempt < max_retries - 1:
                        delay = initial_delay * (2 ** attempt)
                        await asyncio.sleep(delay)
                        continue
                    return None
                
                return data
                
        except aiohttp.ClientError as e:
            if attempt < max_retries - 1:
                delay = initial_delay * (2 ** attempt)
                await asyncio.sleep(delay)
                continue
            return None
        except Exception as e:
            if attempt < max_retries - 1:
                delay = initial_delay * (2 ** attempt)
                await asyncio.sleep(delay)
                continue
            return None
    
    return None

# --- (데이터 검증 함수) ---
def validate_stock_data(data: Optional[Dict]) -> bool:
    """
    주식 데이터의 유효성을 검증합니다.
    
    Args:
        data: 검증할 주식 데이터
    
    Returns:
        유효하면 True, 아니면 False
    """
    if not data:
        return False
    
    # 필수 필드 확인
    required_fields = ['symbol', 'price', 'market_cap', 'change_rate']
    for field in required_fields:
        if field not in data:
            return False
    
    # 가격이 0보다 커야 함
    if data.get('price', 0) <= 0:
        return False
    
    # 시가총액이 0보다 커야 함
    if data.get('market_cap', 0) <= 0:
        return False
    
    # 등락률이 유효한 범위인지 확인 (-100% ~ +1000% 정도로 제한)
    change_rate = data.get('change_rate', 0)
    if not isinstance(change_rate, (int, float)):
        return False
    if change_rate < -100 or change_rate > 1000:
        return False
    
    return True

# --- (필요한 함수 1: 현재가 조회 - 비동기 버전) ---
async def get_stock_price_async(symbol: str, access_token: str, session: aiohttp.ClientSession) -> Optional[Dict]:
    """한투 API에서 특정 종목의 가공된 시세 정보를 비동기로 가져옵니다."""
    url = f"{config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-price"
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": config.APP_KEY,
        "appsecret": config.APP_SECRET,
        "tr_id": "FHKST01010100"
    }
    symbol_6_digit = symbol.zfill(6)
    params = {"fid_cond_mrkt_div_code": "J", "fid_input_iscd": symbol_6_digit}
    
    data = await fetch_with_retry(session, url, headers, params)
    
    if not data:
        return None
    
    try:
        output = data.get('output', {})
        
        market_cap = int(output.get('hts_avls', 0)) * 100_000_000
        change_rate = float(output.get('prdy_ctrt', 0.0))
        sector_name = output.get('bstp_kor_isnm', 'N/A')
        price_str = str(output.get('stck_prpr', '0')).replace(',', '')
        price = int(price_str) if price_str.isdigit() else 0
        
        clean_data = {
            "symbol": symbol_6_digit,            
            "sector": sector_name,  
            "market_cap": market_cap,
            "change_rate": change_rate,
            "price": price
        }
        
        # 데이터 검증
        if not validate_stock_data(clean_data):
            return None
        
        return clean_data
        
    except Exception as e:
        # 에러는 상위에서 집계하여 출력하므로 개별 로그 제거
        return None

# --- (필요한 함수 2: 일봉 차트 조회 - 비동기 버전) ---
async def get_stock_history_async(symbol: str, access_token: str, session: aiohttp.ClientSession) -> Optional[List[int]]:
    """한투 API에서 특정 종목의 일봉 데이터를 비동기로 가져옵니다."""
    url = f"{config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
    
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": config.APP_KEY,
        "appsecret": config.APP_SECRET,
        "tr_id": "FHKST01010400"
    }
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",
        "FID_INPUT_ISCD": symbol.zfill(6),
        "FID_PERIOD_DIV_CODE": "D",
        "FID_ORG_ADJ_PRC": "1"
    }
    
    data = await fetch_with_retry(session, url, headers, params)
    
    if not data:
        return None
    
    try:
        output = data.get('output', [])
        
        history_prices = []
        # 일봉 데이터는 최신이 첫 번째로 옴 (날짜 역순)
        # 날짜 정보도 함께 반환하여 전일 종가를 정확히 식별
        history_with_date = []
        for day_data in output:
            price = day_data.get('stck_clpr')
            date_str = day_data.get('stck_bsop_date', '')  # 일자 정보 (YYYYMMDD 형식)
            if price:
                try:
                    price_int = int(str(price).replace(',', ''))
                    history_prices.append(price_int)
                    if date_str:
                        history_with_date.append({
                            'date': date_str,
                            'close_price': price_int
                        })
                except (ValueError, TypeError):
                    continue
        
        # 날짜 정보가 있으면 반환 (전일 종가 식별용)
        if history_with_date and len(history_with_date) > 0:
            return history_with_date
        
        # 날짜 정보가 없으면 가격만 반환 (하위 호환)
        return history_prices if history_prices else []
        
    except Exception as e:
        # 에러는 상위에서 집계하여 출력하므로 개별 로그 제거
        return None

# --- (하위 호환성을 위한 동기 함수들 - 기존 코드와의 호환성 유지) ---
def get_stock_price(symbol, access_token):
    """한투 API에서 특정 종목의 가공된 시세 정보를 가져옵니다. (동기 버전)"""
    url = f"{config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-price"
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": config.APP_KEY,
        "appsecret": config.APP_SECRET,
        "tr_id": "FHKST01010100"
    }
    symbol_6_digit = symbol.zfill(6)
    params = {"fid_cond_mrkt_div_code": "J", "fid_input_iscd": symbol_6_digit}
    
    try:
        res = requests.get(url, headers=headers, params=params)
        res.raise_for_status()
        
        data = res.json()

        if data['rt_cd'] != '0':
            print(f"  [API Error - Price] {symbol}: {data['msg1']}")
            return None

        output = data['output']
        
        market_cap = int(output.get('hts_avls', 0)) * 100_000_000
        change_rate = float(output.get('prdy_ctrt', 0.0))
        sector_name = output.get('bstp_kor_isnm', 'N/A')
        price_str = output.get('stck_prpr', '0').replace(',', '')
        price = int(price_str) if price_str.isdigit() else 0
        
        clean_data = {
            "symbol": symbol_6_digit,            
            "sector": sector_name,  
            "market_cap": market_cap,
            "change_rate": change_rate,
            "price": price
        }
        
        if not validate_stock_data(clean_data):
            return None
        
        return clean_data
        
    except requests.exceptions.RequestException as e:
        print(f"  [Request Error - Price] {symbol}: {e}")
        return None
    except Exception as e:
        print(f"  [General Error - Price] {symbol}: {e}")
        return None

def get_stock_history(symbol, access_token):
    """한투 API에서 특정 종목의 일봉 데이터를 가져옵니다. (동기 버전)"""
    url = f"{config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice" 
    
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": config.APP_KEY,
        "appsecret": config.APP_SECRET,
        "tr_id": "FHKST01010400"
    }
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",
        "FID_INPUT_ISCD": symbol.zfill(6),
        "FID_PERIOD_DIV_CODE": "D",
        "FID_ORG_ADJ_PRC": "1"
    }
    
    res = None
    try:
        res = requests.get(url, headers=headers, params=params)
        res.raise_for_status() 
        
        data = res.json()

        if data['rt_cd'] != '0':
            print(f"  [API Error - History] {symbol}: {data['msg1']}")
            return None

        output = data.get('output', [])
        
        history_prices = []
        for day_data in output:
            price = day_data.get('stck_clpr')
            if price:
                history_prices.append(int(price.replace(',', '')))
        
        if not history_prices and data['rt_cd'] == '0':
            print(f"  [Debug - History] {symbol}: API 성공(rt_cd=0)했으나 'output'이 비어있습니다.")
            return []

        return history_prices
        
    except requests.exceptions.HTTPError as http_err:
        print(f"  [HTTP Error - History] {symbol}: {http_err}")
        if res is not None:
            print(f"  [Error Raw Response]: {res.text}")
        return None
    except Exception as e:
        print(f"  [General Error - History] {symbol}: {e}")
        return None
