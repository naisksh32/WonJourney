"""백테스팅 계산 엔진 (리팩토링 버전 - notebook 코드 기반)"""
import json
from datetime import datetime
from typing import List, Dict, Optional, Callable, Awaitable
from redis.asyncio import Redis
import pytz

from app.modules.backtesting.data_collector import (
    get_kospi200_history_simple,
    get_all_stocks_history_parallel,
)
from app.modules.backtesting.portfolio_calculator import (
    calculate_date_range,
    filter_assets_by_listing_date,
    calculate_portfolio_returns,
    calculate_monthly_returns,
)
from app.modules.backtesting.backtest_engine import get_asset_listing_date

KST = pytz.timezone('Asia/Seoul')

# Redis 키 상수
REDIS_KEY_BACKTEST_RESULT_PREFIX = "backtest:result:"

# 진행률 콜백 타입
ProgressCallback = Optional[Callable[[int, int], Awaitable[None]]]


async def calculate_portfolio_backtest_async(
    assets: List[Dict],
    days: int = 180,
    rebalancing_period: str = "none",
    redis: Optional[Redis] = None,
    progress_callback: ProgressCallback = None
) -> Dict:
    """
    포트폴리오 백테스팅 계산 (리팩토링 버전)
    
    시나리오:
    1. 사용자가 연도 선택 > 현재 날짜 - n년으로 데이터 수집 > 차트 표시
    2. 기본 설정: 4년, 리밸런싱 없음
    
    Args:
        assets: 포트폴리오 자산 목록
        days: 백테스팅 기간 (일)
        rebalancing_period: 리밸런싱 주기 (none, monthly, quarterly, yearly)
        redis: Redis 클라이언트 (선택)
        progress_callback: 진행률 콜백 함수 (current, total)
    
    Returns:
        {
            "kospi_monthly": [...],
            "kospi_daily": [...],
            "portfolio_monthly": [...],
            "portfolio_daily": [...],
            "metadata": {...}
        }
    """
    # 캐시 사용 안함 (notebook 방식처럼 매번 새로 계산)
    
    if progress_callback:
        await progress_callback(0, 10)
    
    # 1단계: 날짜 범위 계산 (현재 날짜 - n년)
    selected_years = days // 365
    start_date, end_date = calculate_date_range(selected_years)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")
    
    print(f"[백테스팅] 계산된 기간: {start_date_str} ~ {end_date_str} ({days}일, {selected_years}년)")
    
    if progress_callback:
        await progress_callback(1, 10)
    
    # 2단계: 자산 필터링 (상장일 기준)
    filtered_assets, excluded_names, excluded_amount = await filter_assets_by_listing_date(assets, start_date)
    
    print(f"[백테스팅] 자산 필터링 완료: 전체 {len(assets)}개 중 {len(filtered_assets)}개 포함, {len(excluded_names)}개 제외")
    
    if progress_callback:
        await progress_callback(2, 10)
    
    # 3단계: 코스피200 데이터 수집
    kospi_data = await get_kospi200_history_simple(start_date, end_date, redis)
    
    if not kospi_data:
        total_amount = sum(a.get("purchase_price", 0) * a.get("quantity", 0) for a in filtered_assets)
        return {
            "kospi_monthly": [],
            "kospi_daily": [],
            "portfolio_monthly": [],
            "portfolio_daily": [],
            "metadata": {
                "excluded_assets": excluded_names,
                "filtered_count": len(filtered_assets),
                "total_count": len(assets),
                "excluded_amount": excluded_amount,
                "actual_budget": total_amount,
                "requested_start_date": start_date_str,
                "requested_end_date": end_date_str,
            }
        }
    
    if progress_callback:
        await progress_callback(3, 10)
    
    # 4단계: 코스피200 일별/월별 데이터 계산 (나중에 개별 주식 날짜 범위에 맞춰서 필터링됨)
    # 일단 전체 데이터로 계산하고, 나중에 필터링된 데이터로 다시 계산
    kospi_base = kospi_data[0]["close"]
    kospi_daily_all = [
        {"date": item["date"], "value": round((item["close"] / kospi_base) * 100, 2)}
        for item in kospi_data
    ]
    kospi_monthly_all = calculate_monthly_returns(kospi_daily_all)
    
    if progress_callback:
        await progress_callback(4, 10)
    
    # 5단계: 개별 주식 데이터 수집
    stock_assets = [
        {"code": a.get("asset_code"), "weight": 0.0}  # weight는 나중에 계산
        for a in filtered_assets
        if a.get("asset_type") in ["ST", "EF"] and a.get("asset_code")
    ]
    
    stock_histories = {}
    if stock_assets:
        # 실제 weight 계산
        total_amount = sum(a.get("purchase_price", 0) * a.get("quantity", 0) for a in filtered_assets)
        for i, stock in enumerate(stock_assets):
            asset = next((a for a in filtered_assets if a.get("asset_code") == stock["code"]), None)
            if asset:
                amount = asset.get("purchase_price", 0) * asset.get("quantity", 0)
                stock_assets[i]["weight"] = amount / total_amount if total_amount > 0 else 0.0
        
        stock_histories = await get_all_stocks_history_parallel(
            stock_assets, start_date, end_date, redis
        )
    
    if progress_callback:
        await progress_callback(7, 10)
    
    # 6단계: 포트폴리오 수익률 계산
    total_amount = sum(a.get("purchase_price", 0) * a.get("quantity", 0) for a in filtered_assets)
    
    if total_amount == 0:
        return {
            "kospi_monthly": kospi_monthly,
            "kospi_daily": kospi_daily,
            "portfolio_monthly": [],
            "portfolio_daily": [],
            "metadata": {
                "excluded_assets": excluded_names,
                "filtered_count": len(filtered_assets),
                "total_count": len(assets),
                "excluded_amount": excluded_amount,
                "actual_budget": 0,
                "requested_start_date": start_date_str,
                "requested_end_date": end_date_str,
                "actual_start_date": kospi_data[0]["date"] if kospi_data else None,
                "actual_end_date": kospi_data[-1]["date"] if kospi_data else None,
            }
        }
    
    # 개별 주식 데이터의 실제 날짜 범위 확인 (그래프는 이 범위에 맞춰서 그리기)
    stock_dates = set()
    for stock_history in stock_histories.values():
        for item in stock_history:
            stock_dates.add(item["date"])
    
    if stock_dates:
        # 개별 주식 데이터의 최소/최대 날짜
        min_stock_date = min(stock_dates)
        max_stock_date = max(stock_dates)
        print(f"[백테스팅] 개별 주식 데이터 날짜 범위: {min_stock_date} ~ {max_stock_date}")
        
        # 코스피200 데이터를 개별 주식 날짜 범위에 맞춰서 필터링
        kospi_data_filtered = [
            item for item in kospi_data
            if min_stock_date <= item["date"] <= max_stock_date
        ]
        print(f"[백테스팅] 코스피200 데이터 필터링: {len(kospi_data)}일 → {len(kospi_data_filtered)}일 (개별 주식 날짜 범위에 맞춤)")
    else:
        # 개별 주식 데이터가 없으면 코스피200 데이터 그대로 사용
        kospi_data_filtered = kospi_data
    
    # 포트폴리오 수익률 계산 (리밸런싱을 위해 수집 시작일 전달)
    portfolio_daily, rebalance_dates = calculate_portfolio_returns(
        kospi_data_filtered, stock_histories, filtered_assets, rebalancing_period, start_date
    )
    portfolio_monthly = calculate_monthly_returns(portfolio_daily)
    
    # 필터링된 코스피200 데이터로 일별/월별 데이터 재계산
    if kospi_data_filtered:
        kospi_base_filtered = kospi_data_filtered[0]["close"]
        kospi_daily = [
            {"date": item["date"], "value": round((item["close"] / kospi_base_filtered) * 100, 2)}
            for item in kospi_data_filtered
        ]
        kospi_monthly = calculate_monthly_returns(kospi_daily)
    else:
        kospi_daily = []
        kospi_monthly = []
    
    if progress_callback:
        await progress_callback(9, 10)
    
    # 7단계: 결과 구성
    result = {
        "kospi_monthly": kospi_monthly,
        "kospi_daily": kospi_daily,
        "portfolio_monthly": portfolio_monthly,
        "portfolio_daily": portfolio_daily,
        "stock_histories": stock_histories,  # 예측에 사용할 개별 주식 히스토리 데이터 (12개 피처)
        "filtered_assets": filtered_assets,  # 백테스팅 기간에 포함된 필터링된 종목 정보
        "metadata": {
            "excluded_assets": excluded_names,
            "filtered_count": len(filtered_assets),
            "total_count": len(assets),
            "excluded_amount": excluded_amount,
            "actual_budget": total_amount,
            "rebalance_dates": rebalance_dates,
            "requested_start_date": start_date_str,
            "requested_end_date": end_date_str,
            "actual_start_date": kospi_data[0]["date"] if kospi_data else None,
            "actual_end_date": kospi_data[-1]["date"] if kospi_data else None,
        }
    }
    
    # 캐시 사용 안함
    
    if progress_callback:
        await progress_callback(10, 10)
    
    print(f"[백테스팅] 백테스팅 계산 완료: {len(portfolio_daily)}일 데이터")
    
    return result

