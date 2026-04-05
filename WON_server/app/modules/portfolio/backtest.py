"""포트폴리오 현재가치 계산"""
from datetime import datetime
from typing import List, Dict, Optional
import math
import asyncio
import aiohttp

from app.modules.market.kis_api import get_current_price, get_access_token
from app.core.config import settings

# 한국 기준금리 연도별 데이터 (한국은행 기준금리 기준)
YEARLY_BASE_RATE = {
    2015: 1.50,
    2016: 1.25,
    2017: 1.25,
    2018: 1.50,
    2019: 1.50,
    2020: 0.50,
    2021: 0.50,
    2022: 2.50,
    2023: 3.25,
    2024: 3.25,
    2025: 3.25,
}

BOND_SPREAD = 0.5  # 채권 스프레드 (연 0.5%)


def get_base_rate_for_year(year: int) -> float:
    """연도에 해당하는 기준금리 조회"""
    if year in YEARLY_BASE_RATE:
        return YEARLY_BASE_RATE[year] / 100.0
    if year < min(YEARLY_BASE_RATE.keys()):
        return YEARLY_BASE_RATE[min(YEARLY_BASE_RATE.keys())] / 100.0
    return YEARLY_BASE_RATE[max(YEARLY_BASE_RATE.keys())] / 100.0


async def get_current_price_async(asset_code: str, session: aiohttp.ClientSession, semaphore: asyncio.Semaphore) -> float:
    """
    개별 자산 현재가 조회 (비동기)
    
    Args:
        asset_code: 종목코드 (6자리)
        session: aiohttp ClientSession
        semaphore: 동시 요청 제한용 Semaphore
    
    Returns:
        현재가 (float), 조회 실패 시 0
    """
    async with semaphore:
        try:
            access_token = get_access_token()
            base_url = settings.kis_base_url
            if not base_url:
                return 0

            url = f"{base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
            
            headers = {
                "content-type": "application/json; charset=utf-8",
                "authorization": f"Bearer {access_token}",
                "appkey": settings.kis_app_key or "",
                "appsecret": settings.kis_app_secret or "",
                "tr_id": "FHKST01010100",
            }
            
            params = {
                "fid_cond_mrkt_div_code": "J",
                "fid_input_iscd": asset_code.zfill(6)
            }
            
            async with session.get(url, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=10)) as res:
                res.raise_for_status()
                data = await res.json()
                
                if "output" not in data:
                    return 0
                
                price_str = data["output"].get("stck_prpr", "0")
                return float(price_str.replace(",", ""))
        
        except Exception as e:
            print(f"현재가 조회 오류 {asset_code}: {e}")
            return 0


async def calculate_asset_values_async(assets: List[Dict]) -> List[Dict]:
    """
    개별 자산별 현재가치 계산 (비동기 병렬 처리)
    
    Returns:
        [
            {
                "asset_name": str,
                "asset_type": str,
                "purchase_price": int,
                "current_price": int,
                "quantity": int,
                "purchase_amount": int,
                "current_amount": int,
                "return_rate": float,
            },
            ...
        ]
    """
    annual_rate = 0.035  # 연 3.5%
    result = []
    
    # 주식/ETF/채권 자산만 필터링하여 병렬로 현재가 조회
    stock_assets = []
    for i, asset in enumerate(assets):
        asset_type = asset.get("asset_type")
        asset_code = asset.get("asset_code")
        if asset_type != "CH" and asset_code:
            stock_assets.append((i, asset_code))
    
    # 병렬로 현재가 조회
    price_map = {}
    if stock_assets:
        MAX_CONCURRENT = 10  # 동시 요청 제한
        semaphore = asyncio.Semaphore(MAX_CONCURRENT)
        timeout = aiohttp.ClientTimeout(total=30)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async def fetch_price(index: int, code: str):
                price = await get_current_price_async(code, session, semaphore)
                return (index, price)
            
            tasks = [fetch_price(idx, code) for idx, code in stock_assets]
            prices = await asyncio.gather(*tasks, return_exceptions=True)
            
            for price_result in prices:
                if isinstance(price_result, Exception):
                    continue
                idx, price = price_result
                price_map[idx] = price
    
    # 자산별 가치 계산
    for i, asset in enumerate(assets):
        asset_type = asset.get("asset_type")
        asset_name = asset.get("asset_name", "")
        purchase_price = asset.get("purchase_price", 0)
        quantity = asset.get("quantity", 0)
        purchased_at = asset.get("purchased_at")
        
        purchase_amount = purchase_price * quantity
        
        if asset_type == "CH":  # 현금
            # 기준금리 적용 (복리 계산)
            if purchased_at:
                try:
                    purchase_date = datetime.fromisoformat(str(purchased_at))
                    days_held = (datetime.now() - purchase_date).days
                    
                    # 구매 연도와 현재 연도의 평균 금리 사용
                    purchase_year = purchase_date.year
                    current_year = datetime.now().year
                    
                    # 기간이 여러 해에 걸쳐 있으면 연도별로 계산
                    if purchase_year == current_year:
                        # 같은 해면 해당 연도 금리 사용
                        annual_rate = get_base_rate_for_year(purchase_year)
                        # 복리 계산: (1 + r)^(days/365)
                        current_amount = purchase_amount * math.pow(1 + annual_rate, days_held / 365.0)
                    else:
                        # 여러 해에 걸쳐 있으면 구매일부터 현재까지 복리 계산
                        current_amount = purchase_amount
                        current_date = purchase_date
                        while current_date.year < current_year:
                            year_rate = get_base_rate_for_year(current_date.year)
                            days_in_year = (datetime(current_date.year + 1, 1, 1) - current_date).days
                            current_amount = current_amount * math.pow(1 + year_rate, days_in_year / 365.0)
                            current_date = datetime(current_date.year + 1, 1, 1)
                        
                        # 마지막 해 계산
                        if current_date.year == current_year:
                            year_rate = get_base_rate_for_year(current_year)
                            days_remaining = (datetime.now() - current_date).days
                            current_amount = current_amount * math.pow(1 + year_rate, days_remaining / 365.0)
                    
                    current_price = int(current_amount / quantity) if quantity > 0 else purchase_price
                except Exception as e:
                    print(f"현금 가치 계산 오류: {e}")
                    current_amount = purchase_amount
                    current_price = purchase_price
            else:
                current_amount = purchase_amount
                current_price = purchase_price
        else:  # 주식/ETF/채권
            asset_code = asset.get("asset_code")
            if asset_code and i in price_map:
                current_price = price_map[i]
                current_amount = current_price * quantity if current_price > 0 else purchase_amount
                if current_price == 0:
                    current_price = purchase_price
            else:
                current_price = purchase_price
                current_amount = purchase_amount
        
        return_rate = ((current_amount - purchase_amount) / purchase_amount * 100) if purchase_amount > 0 else 0
        
        result.append({
            "asset_name": asset_name or "이름 없음",
            "asset_type": asset_type,
            "purchase_price": int(purchase_price),
            "current_price": int(current_price),
            "quantity": quantity,
            "purchase_amount": int(purchase_amount),
            "current_amount": int(current_amount),
            "return_rate": round(return_rate, 2),
        })
    
    return result


def calculate_asset_values(assets: List[Dict]) -> List[Dict]:
    """
    개별 자산별 현재가치 계산 (동기 버전 - 하위 호환성)
    """
    return asyncio.run(calculate_asset_values_async(assets))


async def calculate_portfolio_value_async(assets: List[Dict]) -> Dict:
    """
    포트폴리오 현재가치 계산 (비동기 병렬 처리)
    - 주식/ETF/채권: 현재가
    - 현금: 기준금리 적용 (연 3.5%)
    """
    from datetime import datetime
    
    total_purchase = 0  # 매입가 총액
    total_current = 0   # 현재가 총액
    
    # 주식/ETF/채권 자산만 필터링하여 병렬로 현재가 조회
    stock_assets = []
    for i, asset in enumerate(assets):
        asset_type = asset.get("asset_type")
        asset_code = asset.get("asset_code")
        if asset_type != "CH" and asset_code:
            stock_assets.append((i, asset_code))
    
    # 병렬로 현재가 조회
    price_map = {}
    if stock_assets:
        MAX_CONCURRENT = 10  # 동시 요청 제한
        semaphore = asyncio.Semaphore(MAX_CONCURRENT)
        timeout = aiohttp.ClientTimeout(total=30)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async def fetch_price(index: int, code: str):
                price = await get_current_price_async(code, session, semaphore)
                return (index, price)
            
            tasks = [fetch_price(idx, code) for idx, code in stock_assets]
            prices = await asyncio.gather(*tasks, return_exceptions=True)
            
            for price_result in prices:
                if isinstance(price_result, Exception):
                    continue
                idx, price = price_result
                price_map[idx] = price
    
    # 자산별 가치 계산
    for i, asset in enumerate(assets):
        asset_type = asset.get("asset_type")
        purchase_price = asset.get("purchase_price", 0)
        quantity = asset.get("quantity", 0)
        purchased_at = asset.get("purchased_at")
        
        purchase_amount = purchase_price * quantity
        total_purchase += purchase_amount
        
        if asset_type == "CH":
            # 현금: 기준금리 적용 (복리 계산)
            if purchased_at:
                try:
                    purchase_date = datetime.fromisoformat(str(purchased_at))
                    days_held = (datetime.now() - purchase_date).days
                    
                    # 구매 연도와 현재 연도의 평균 금리 사용
                    purchase_year = purchase_date.year
                    current_year = datetime.now().year
                    
                    # 기간이 여러 해에 걸쳐 있으면 연도별로 계산
                    if purchase_year == current_year:
                        annual_rate = get_base_rate_for_year(purchase_year)
                        current_value = purchase_amount * math.pow(1 + annual_rate, days_held / 365.0)
                    else:
                        current_value = purchase_amount
                        current_date = purchase_date
                        while current_date.year < current_year:
                            year_rate = get_base_rate_for_year(current_date.year)
                            days_in_year = (datetime(current_date.year + 1, 1, 1) - current_date).days
                            current_value = current_value * math.pow(1 + year_rate, days_in_year / 365.0)
                            current_date = datetime(current_date.year + 1, 1, 1)
                        
                        if current_date.year == current_year:
                            year_rate = get_base_rate_for_year(current_year)
                            days_remaining = (datetime.now() - current_date).days
                            current_value = current_value * math.pow(1 + year_rate, days_remaining / 365.0)
                except Exception as e:
                    print(f"현금 가치 계산 오류: {e}")
                    current_value = purchase_amount
            else:
                current_value = purchase_amount
        else:
            # 주식/ETF/채권: 현재가 조회
            asset_code = asset.get("asset_code")
            if asset_code and i in price_map:
                current_price = price_map[i]
                current_value = current_price * quantity if current_price > 0 else purchase_amount
            else:
                current_value = purchase_amount
        
        total_current += current_value
    
    return_rate = ((total_current - total_purchase) / total_purchase * 100) if total_purchase > 0 else 0
    
    return {
        "total_purchase": int(total_purchase),
        "total_current": int(total_current),
        "return_rate": round(return_rate, 2),
    }


def calculate_portfolio_value(assets: List[Dict]) -> Dict:
    """
    포트폴리오 현재가치 계산 (동기 버전 - 하위 호환성)
    """
    return asyncio.run(calculate_portfolio_value_async(assets))

