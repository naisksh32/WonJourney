"""포트폴리오 백테스팅 계산 모듈"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from collections import defaultdict
import pytz

from app.modules.backtesting.data_collector import get_kospi200_history_simple, get_all_stocks_history_parallel
from app.modules.backtesting.backtest_engine import (
    get_base_rate_for_date,
    get_bond_rate_for_date,
    get_asset_listing_date,
)

KST = pytz.timezone('Asia/Seoul')


def calculate_date_range(years: int) -> tuple[datetime, datetime]:
    """
    현재 날짜 기준으로 N년 전부터 현재까지의 날짜 범위 계산 (노트북 방식)
    
    노트북처럼: start = today - timedelta(days=365 * years)
    예: 현재가 2025년 12월 3일이고 years=4이면
    → 2021년 12월 3일 ~ 2025년 12월 3일

    Args:
        years: 년수

    Returns:
        (start_date, end_date)
    """
    from datetime import timedelta
    
    end_date = datetime.now(KST).replace(tzinfo=None)
    
    # 노트북 방식: timedelta(days=365 * years) 사용
    start_date = end_date - timedelta(days=365 * years)
    
    print(f"[백테스팅] 날짜 범위 계산: {years}년 선택")
    print(f"[백테스팅] 현재 날짜: {end_date.strftime('%Y-%m-%d')}")
    print(f"[백테스팅] 계산된 시작일: {start_date.strftime('%Y-%m-%d')}")
    print(f"[백테스팅] 계산된 종료일: {end_date.strftime('%Y-%m-%d')}")
    
    return start_date, end_date


async def filter_assets_by_listing_date(
    assets: List[Dict],
    start_date: datetime
) -> tuple[List[Dict], List[str], float]:
    """
    상장일 기준으로 자산 필터링 (async 버전)
    
    Returns:
        (filtered_assets, excluded_names, excluded_amount)
    """
    filtered = []
    excluded_names = []
    excluded_amount = 0.0
    
    for asset in assets:
        asset_code = asset.get("asset_code")
        asset_name = asset.get("asset_name", asset_code or "알 수 없음")
        asset_type = asset.get("asset_type", "")
        asset_amount = asset.get("purchase_price", 0) * asset.get("quantity", 0)
        
        # 현금은 항상 포함
        if asset_type == "CH":
            filtered.append(asset)
            continue
        
        # 상장일 확인
        listing_date = asset.get("listing_date")
        if not listing_date and asset_code:
            listing_date = await get_asset_listing_date(asset_code)
        
        if not listing_date:
            excluded_names.append(asset_name)
            excluded_amount += asset_amount
            continue
        
        # 상장일이 시작일보다 늦으면 제외
        try:
            if isinstance(listing_date, str):
                listing_date_obj = datetime.fromisoformat(listing_date.split('T')[0]).date()
            else:
                listing_date_obj = listing_date
            
            if listing_date_obj > start_date.date():
                excluded_names.append(asset_name)
                excluded_amount += asset_amount
                continue
        except Exception:
            excluded_names.append(asset_name)
            excluded_amount += asset_amount
            continue
        
        filtered.append(asset)
    
    return filtered, excluded_names, excluded_amount


def calculate_portfolio_returns(
    kospi_data: List[Dict],
    stock_histories: Dict[str, List[Dict]],
    assets: List[Dict],
    rebalancing_period: str = "none",
    start_date: Optional[datetime] = None
) -> tuple[List[Dict], List[str]]:
    """
    포트폴리오 일별 수익률 계산
    
    Args:
        kospi_data: 코스피200 일별 데이터
        stock_histories: 개별 주식 일별 데이터
        assets: 자산 목록
        rebalancing_period: 리밸런싱 주기 (none, monthly, quarterly, yearly)
        start_date: 수집 시작일 (리밸런싱 간격 계산용)
    
    Returns:
        (portfolio_daily_returns, rebalance_dates)
    """
    if not kospi_data:
        return [], []
    
    # 수집 시작일 설정 (없으면 첫 번째 데이터 날짜 사용)
    if start_date is None:
        first_date_str = kospi_data[0]["date"]
        start_date = datetime.strptime(first_date_str, "%Y%m%d")
    
    # 초기 비중 계산
    total_amount = sum(a.get("purchase_price", 0) * a.get("quantity", 0) for a in assets)
    if total_amount == 0:
        return [], []
    
    stock_assets = []
    bond_weight = 0.0
    cash_weight = 0.0
    
    for asset in assets:
        asset_type = asset.get("asset_type")
        amount = asset.get("purchase_price", 0) * asset.get("quantity", 0)
        weight = amount / total_amount
        
        if asset_type in ["ST", "EF"]:
            stock_assets.append({
                "code": asset.get("asset_code"),
                "weight": weight,
            })
        elif asset_type == "BD":
            bond_weight += weight
        elif asset_type == "CH":
            cash_weight += weight
    
    stock_weight = sum(s["weight"] for s in stock_assets)
    initial_weights = {
        "stock": stock_weight,
        "bond": bond_weight,
        "cash": cash_weight,
    }
    
    # 주식 가격 매핑
    stock_prices_by_date = defaultdict(dict)
    for asset_code, history in stock_histories.items():
        for item in history:
            stock_prices_by_date[item["date"]][asset_code] = item["close"]
    
    # 초기 주식 가격 설정
    stock_prev_prices = {}
    for stock in stock_assets:
        asset_code = stock["code"]
        if asset_code in stock_histories and stock_histories[asset_code]:
            first_date = stock_histories[asset_code][0]["date"]
            if first_date in stock_prices_by_date and asset_code in stock_prices_by_date[first_date]:
                stock_prev_prices[asset_code] = stock_prices_by_date[first_date][asset_code]
    
    # 일별 포트폴리오 계산
    portfolio_daily_returns = []
    portfolio_value = 100.0
    prev_kospi_close = kospi_data[0]["close"]
    
    # 리밸런싱 관련
    enable_rebalancing = rebalancing_period != "none"
    current_weights = initial_weights.copy()
    rebalance_dates = []
    
    # 리밸런싱 간격 설정 (데이터 인덱스 기준, 거래일 기준)
    # 주식 시장은 주말과 공휴일을 제외하므로:
    # - 월간: 약 20-22 거래일 (평균 21일)
    # - 분기: 약 60-66 거래일 (평균 63일)
    # - 연간: 약 240-250 거래일 (평균 245일)
    rebalance_interval = None
    if rebalancing_period == "monthly":
        rebalance_interval = 21  # 약 1개월 거래일 (30일 중 주말/공휴일 제외)
    elif rebalancing_period == "quarterly":
        rebalance_interval = 63  # 약 3개월 거래일 (90일 중 주말/공휴일 제외)
    elif rebalancing_period == "yearly":
        rebalance_interval = 250  # 약 1년 거래일 (365일 중 주말/공휴일 제외)
    
    # 리밸런싱 시 각 자산별 가치 추적
    stock_value = initial_weights["stock"] * 100.0
    bond_value = initial_weights["bond"] * 100.0
    cash_value = initial_weights["cash"] * 100.0
    
    # 데이터 인덱스로 리밸런싱 체크
    for idx, item in enumerate(kospi_data):
        date_str = item["date"]
        curr_kospi_close = item["close"]
        kospi_change = (curr_kospi_close - prev_kospi_close) / prev_kospi_close if prev_kospi_close > 0 else 0.0
        
        # 리밸런싱 체크 (차트 x축 데이터 인덱스 기준, 시작일 제외)
        should_rebalance = False
        if enable_rebalancing and rebalance_interval is not None:
            # 시작일(인덱스 0)은 제외하고, 그 다음부터 간격으로 리밸런싱
            if idx > 0 and (idx % rebalance_interval == 0):
                should_rebalance = True
            
            if should_rebalance:
                # 리밸런싱 실행: 현재 가치를 초기 비중으로 재배분
                total_value = stock_value + bond_value + cash_value
                stock_value = total_value * initial_weights["stock"]
                bond_value = total_value * initial_weights["bond"]
                cash_value = total_value * initial_weights["cash"]
                portfolio_value = total_value
                current_weights = initial_weights.copy()
                
                rebalance_dates.append(date_str)
        
        # 개별 주식 수익률 계산
        stock_return = 0.0
        if stock_weight > 0:
            for stock in stock_assets:
                asset_code = stock["code"]
                weight = stock["weight"]
                
                if asset_code in stock_prev_prices:
                    if date_str in stock_prices_by_date and asset_code in stock_prices_by_date[date_str]:
                        current_price = stock_prices_by_date[date_str][asset_code]
                        prev_price = stock_prev_prices[asset_code]
                        if prev_price > 0:
                            stock_return += (weight / stock_weight) * ((current_price - prev_price) / prev_price)
                            stock_prev_prices[asset_code] = current_price
                        else:
                            stock_return += (weight / stock_weight) * kospi_change
                    else:
                        stock_return += (weight / stock_weight) * kospi_change
                else:
                    stock_return += (weight / stock_weight) * kospi_change
        
        # 금리 계산
        base_rate = get_base_rate_for_date(date_str)
        bond_rate = get_bond_rate_for_date(date_str)
        daily_cash_rate = base_rate / 365.0
        daily_bond_rate = bond_rate / 365.0
        
        # 포트폴리오 수익률 적용
        if enable_rebalancing:
            stock_value = stock_value * (1 + stock_return) if stock_weight > 0 else stock_value
            bond_value = bond_value * (1 + daily_bond_rate) if bond_weight > 0 else bond_value
            cash_value = cash_value * (1 + daily_cash_rate) if cash_weight > 0 else cash_value
            portfolio_value = stock_value + bond_value + cash_value
        else:
            daily_change = (
                stock_weight * stock_return +
                bond_weight * daily_bond_rate +
                cash_weight * daily_cash_rate
            )
            portfolio_value = portfolio_value * (1 + daily_change)
        
        portfolio_daily_returns.append({"date": date_str, "value": round(portfolio_value, 2)})
        prev_kospi_close = curr_kospi_close
    
    return portfolio_daily_returns, rebalance_dates


def calculate_monthly_returns(daily_data: List[Dict]) -> List[Dict]:
    """일별 데이터를 월별로 변환"""
    monthly_data = defaultdict(list)
    
    for item in daily_data:
        month_key = item["date"][:6]  # YYYYMM
        monthly_data[month_key].append(item)
    
    monthly_returns = []
    for month in sorted(monthly_data.keys()):
        month_items = monthly_data[month]
        if month_items:
            monthly_returns.append({
                "date": month_items[-1]["date"],
                "value": month_items[-1]["value"]
            })
    
    return monthly_returns

