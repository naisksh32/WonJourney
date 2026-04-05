from typing import Dict, Optional, Callable, List
from sqlalchemy.orm import Session
from fastapi import Depends
from redis.asyncio import Redis
import random
import numpy as np
import pandas as pd
import warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta

try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.stattools import adfuller
    ARIMA_AVAILABLE = True
    # ARIMA 관련 경고 필터링
    warnings.filterwarnings('ignore', category=UserWarning, module='statsmodels')
    warnings.filterwarnings('ignore', category=RuntimeWarning, module='statsmodels')
except ImportError:
    ARIMA_AVAILABLE = False
    print("[경고] statsmodels가 설치되지 않았습니다. ARIMA 예측을 건너뜁니다.")

from app.db.database import get_db
from app.db.redis_client import get_redis
from app.modules.portfolio.service import PortfolioService
from app.modules.portfolio.repository import PortfolioRepository
from app.modules.backtesting.backtest_engine_refactored import calculate_portfolio_backtest_async
import json


class BacktestingService:
    def __init__(self, db: Session, redis: Optional[Redis] = None):
        self.db = db
        self.redis = redis
        self.portfolio_repo = PortfolioRepository(db)
        self.portfolio_service = PortfolioService(self.portfolio_repo)

    async def get_portfolio_backtest(
        self,
        user_id: int,
        portfolio_id: int,
        days: int = 180,
        rebalancing_period: str = "none",
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> Dict:
        """
        포트폴리오 백테스팅 결과 조회
        
        Args:
            user_id: 사용자 ID
            portfolio_id: 포트폴리오 ID
            days: 백테스팅 기간 (일)
            rebalancing_period: 리밸런싱 주기 (none, monthly, quarterly, yearly)
            progress_callback: 진행률 콜백 함수 (current, total)
        
        Returns:
            {"kospi": [...], "portfolio": [...]}
        """
        # 포트폴리오 조회
        portfolio_data = await self.portfolio_service.get_portfolio_detail(
            user_id=user_id,
            portfolio_id=portfolio_id,
        )
        
        # 백테스팅 계산 (비동기 버전 사용)
        result = await calculate_portfolio_backtest_async(
            assets=portfolio_data.get("assets", []),
            days=days,
            rebalancing_period=rebalancing_period,
            redis=self.redis,
            progress_callback=progress_callback
        )
        
        # 예측에 사용할 수 있도록 Redis에 캐시 (stock_histories와 filtered_assets 포함)
        if self.redis and result.get("stock_histories"):
            cache_key = f"backtest:result:{portfolio_id}:{days}"
            # stock_histories와 filtered_assets만 캐시 (나머지는 프론트엔드에 전달)
            cache_data = {
                "stock_histories": result.get("stock_histories", {}),
                "filtered_assets": result.get("filtered_assets", []),
                "portfolio_daily": result.get("portfolio_daily", []),
                "kospi_daily": result.get("kospi_daily", []),
            }
            try:
                await self.redis.setex(
                    cache_key,
                    3600,  # 1시간 TTL
                    json.dumps(cache_data, default=str)  # datetime 등 직렬화 처리
                )
                print(f"[백테스팅] 결과 캐시 저장: {cache_key}")
            except Exception as e:
                print(f"[백테스팅] 캐시 저장 실패: {e}")
        
        return result

    async def get_portfolio_prediction(
        self,
        user_id: int,
        portfolio_id: int,
        prediction_days: int = 365,
        backtest_days: int = 365,
        arima_p: int = 2,
        arima_d: int = 1,
        arima_q: int = 2,
    ) -> Dict:
        """
        포트폴리오 머신러닝 예측 결과 조회
        
        Args:
            user_id: 사용자 ID
            portfolio_id: 포트폴리오 ID
            prediction_days: 예측 기간 (일)
            backtest_days: 백테스팅 기간 (일), 예측에 사용할 데이터 기간
        
        Returns:
            {
                "portfolio_daily": [...],
                "kospi_daily": [...],
                "metadata": {...}
            }
        """
        # TODO: 실제 머신러닝 모델을 사용한 예측 로직 구현
        # 현재는 모의 데이터 반환 (백테스팅 결과를 기반으로 간단한 추정)
        
        # 포트폴리오 조회
        portfolio_data = await self.portfolio_service.get_portfolio_detail(
            user_id=user_id,
            portfolio_id=portfolio_id,
        )
        
        # 백테스팅 결과 조회 (캐시에서 먼저 확인, 없으면 새로 계산)
        cache_key = f"backtest:result:{portfolio_id}:{backtest_days}"
        backtest_result = None
        
        if self.redis:
            try:
                cached_data = await self.redis.get(cache_key)
                if cached_data:
                    backtest_result = json.loads(cached_data)
                    print(f"[예측] 백테스팅 결과 캐시에서 로드: {cache_key} (데이터 수집 없이 예측 진행)")
            except Exception as e:
                print(f"[예측] 캐시 로드 실패: {e}, 백테스팅 재실행")
        
        # 캐시에 없으면 백테스팅 재실행 (데이터 수집 필요)
        if not backtest_result:
            print(f"[예측] 백테스팅 결과 캐시 없음, 백테스팅 재실행 (데이터 수집)")
            backtest_result = await calculate_portfolio_backtest_async(
                assets=portfolio_data.get("assets", []),
                days=backtest_days,  # 사용자가 선택한 백테스팅 기간
                rebalancing_period="none",
                redis=self.redis,
                progress_callback=None
            )
        
        # 백테스팅 마지막 날짜와 값 추출
        portfolio_daily_backtest = backtest_result.get("portfolio_daily", [])
        kospi_daily_backtest = backtest_result.get("kospi_daily", [])
        stock_histories_from_backtest = backtest_result.get("stock_histories", {})  # 백테스팅에서 수집한 개별 주식 히스토리 (12개 피처)
        filtered_assets_from_backtest = backtest_result.get("filtered_assets", [])  # 백테스팅에서 필터링된 종목 정보
        
        # 백테스팅 시작일과 마지막 날짜 파싱 (YYYYMMDD 형식)
        last_backtest_date_str = None
        first_backtest_date_str = None
        if portfolio_daily_backtest:
            last_backtest_date_str = portfolio_daily_backtest[-1].get("date", "")
            first_backtest_date_str = portfolio_daily_backtest[0].get("date", "")
        
        # 마지막 값 (백테스팅 결과는 100 기준이므로 그대로 사용)
        last_portfolio_value = portfolio_daily_backtest[-1].get("value", 100.0) if portfolio_daily_backtest else 100.0
        # 코스피는 예측하지 않지만 백테스팅 데이터는 유지
        last_kospi_value = kospi_daily_backtest[-1].get("value", 100.0) if kospi_daily_backtest else 100.0
        
        # 예측 시작 날짜 계산 (백테스팅 마지막 날짜 다음 거래일)
        import pytz
        
        KST = pytz.timezone('Asia/Seoul')
        
        if last_backtest_date_str:
            # YYYYMMDD 형식의 날짜를 datetime으로 변환
            last_backtest_date = datetime.strptime(last_backtest_date_str, "%Y%m%d")
            # 다음 거래일부터 시작
            start_date = last_backtest_date + timedelta(days=1)
        else:
            # 백테스팅 데이터가 없으면 오늘부터 시작
            start_date = datetime.now(KST).replace(tzinfo=None)
        
        # 예측 기간 계산 (prediction_days 기간 안에서 거래일만 추출)
        # 예: 30일 선택 → 시작일부터 30일 후까지의 기간에서 거래일(월~금)만 추출
        prediction_dates = []
        end_date = start_date + timedelta(days=prediction_days)
        current_date = start_date

        while current_date < end_date:
            # 주말 제외 (월~금만 거래일로 포함)
            if current_date.weekday() < 5:  # 0=월요일, 4=금요일
                prediction_dates.append(current_date.strftime("%Y%m%d"))
            current_date += timedelta(days=1)
        
        # 예측 데이터의 첫 번째 날짜를 백테스팅 마지막 날짜로 설정 (연결을 위해)
        if last_backtest_date_str and prediction_dates:
            # 첫 번째 예측 날짜를 백테스팅 마지막 날짜로 변경
            prediction_dates_with_start = [last_backtest_date_str] + prediction_dates
        else:
            prediction_dates_with_start = prediction_dates
        
        # 머신러닝 모델을 사용한 예측 데이터 생성
        portfolio_daily = []
        kospi_daily = []
        
        # 백테스팅에서 필터링된 종목만 사용 (기간에 없는 주식은 이미 제외됨)
        # 주식/ETF만 필터링 (채권/현금은 예측하지 않음)
        # 그리고 stock_histories에 실제 데이터가 있는 종목만 사용
        stock_assets = [
            asset for asset in filtered_assets_from_backtest 
            if asset.get("asset_type") in ["ST", "EF"] 
            and asset.get("asset_code")
            and asset.get("asset_code") in stock_histories_from_backtest
        ]
        
        print(f"[예측] 백테스팅에서 필터링된 종목 사용: {len(stock_assets)}개 종목 (백테스팅 기간에 포함되고 데이터가 있는 종목만)")
        
        if not stock_assets:
            # 주식이 없으면 포트폴리오 value만 사용
            portfolio_history = [
                {"date": item.get("date", ""), "value": item.get("value", 100.0)} 
                for item in portfolio_daily_backtest
            ]
            from app.modules.backtesting.lstm_predictor import predict_with_lstm_multi
            portfolio_predictions = predict_with_lstm_multi(
                history_list=portfolio_history,
                n_predictions=len(prediction_dates),
                params=None,
                seed=42
            )
        else:
            # Redis에서 LSTM 파라미터 읽기
            lstm_params = None
            try:
                REDIS_KEY_LSTM_PARAMS = "admin:lstm:params"
                params_json = await self.redis.get(REDIS_KEY_LSTM_PARAMS)
                if params_json:
                    lstm_params = json.loads(params_json)
                    print(f"[LSTM] Redis에서 파라미터 로드: {lstm_params}")
                else:
                    print(f"[LSTM] Redis에 파라미터 없음, 기본값 사용")
            except Exception as e:
                print(f"[LSTM] 파라미터 로드 실패: {e}, 기본값 사용")
            
            # 각 주식별 예측값 저장
            from app.modules.backtesting.lstm_predictor import predict_with_lstm_multi
            import pytz
            
            KST = pytz.timezone('Asia/Seoul')
            
            print(f"[예측] 각 주식 개별 예측 시작: {len(stock_assets)}개 종목")
            print(f"[예측] 백테스팅에서 수집한 히스토리 데이터 재사용 (중복 수집 방지)")
            print(f"[예측] 예측할 거래일 수: {len(prediction_dates)}")
            
            stock_predictions = {}  # {asset_code: [예측값 리스트]}
            stock_histories = {}  # {asset_code: [히스토리 리스트]} - 마지막 가격 조회용
            
            for asset in stock_assets:
                asset_code = asset.get("asset_code")
                if not asset_code:
                    continue
                
                try:
                    # 백테스팅에서 수집한 히스토리 데이터 재사용
                    stock_history = stock_histories_from_backtest.get(asset_code)
                    
                    if not stock_history or len(stock_history) < 30:
                        print(f"[예측] {asset_code} 백테스팅 히스토리 부족 또는 없음, 스킵")
                        continue
                    
                    # 히스토리 저장 (마지막 가격 조회용)
                    stock_histories[asset_code] = stock_history
                    
                    # 각 주식 예측
                    stock_pred = predict_with_lstm_multi(
                        history_list=stock_history,
                        n_predictions=len(prediction_dates),
                        params=lstm_params,
                        seed=42
                    )
                    
                    stock_predictions[asset_code] = stock_pred
                    print(f"[예측] {asset_code} 예측 완료: {len(stock_pred)}일")
                    
                except Exception as e:
                    print(f"[예측] {asset_code} 예측 실패: {e}")
                    continue
            
            # 각 주식 예측값을 비중에 따라 합산하여 포트폴리오 예측값 계산
            if not stock_predictions:
                # 예측 실패 시 포트폴리오 value 사용
                portfolio_history = [
                    {"date": item.get("date", ""), "value": item.get("value", 100.0)} 
                    for item in portfolio_daily_backtest
                ]
                portfolio_predictions = predict_with_lstm_multi(
                    history_list=portfolio_history,
                    n_predictions=len(prediction_dates),
                    params=lstm_params,
                    seed=42
                )
            else:
                # 각 주식의 초기 가치와 비중 계산 (백테스팅 시작 기준)
                asset_weights = {}  # {asset_code: weight} - 백테스팅 시작 시점 기준
                asset_initial_prices = {}  # {asset_code: initial_price}
                asset_last_prices = {}  # {asset_code: last_price} - 백테스팅 마지막 시점 가격
                
                # 백테스팅 시작 시점의 포트폴리오 가치 계산
                total_stock_value = 0.0
                for asset in stock_assets:
                    asset_code = asset.get("asset_code")
                    if asset_code not in stock_predictions:
                        continue
                    
                    asset_value = asset.get("purchase_price", 0) * asset.get("quantity", 0)
                    total_stock_value += asset_value
                    asset_weights[asset_code] = asset_value
                    asset_initial_prices[asset_code] = asset.get("purchase_price", 0)
                
                # 백테스팅 마지막 날짜의 각 주식 가격 (이미 수집한 히스토리에서)
                for asset_code in stock_predictions.keys():
                    if asset_code in stock_histories and stock_histories[asset_code]:
                        # 이미 수집한 히스토리에서 마지막 종가 가져오기
                        last_item = stock_histories[asset_code][-1]
                        asset_last_prices[asset_code] = (
                            last_item.get("stck_clpr") or 
                            last_item.get("close") or 
                            asset_initial_prices.get(asset_code, 0)
                        )
                    else:
                        asset_last_prices[asset_code] = asset_initial_prices.get(asset_code, 0)
                
                # 각 날짜별로 포트폴리오 예측값 계산 (백테스팅 시작 100 기준)
                portfolio_predictions = []
                for day_idx in range(len(prediction_dates)):
                    portfolio_value = 0.0
                    
                    for asset_code, weight in asset_weights.items():
                        if asset_code not in stock_predictions:
                            continue
                        
                        # 예측된 주가
                        if day_idx < len(stock_predictions[asset_code]):
                            predicted_price = stock_predictions[asset_code][day_idx]
                            last_price = asset_last_prices.get(asset_code, asset_initial_prices.get(asset_code, 0))
                            
                            if last_price > 0:
                                # 마지막 가격 대비 예측 가격 비율
                                price_ratio = predicted_price / last_price
                                portfolio_value += weight * price_ratio
                            else:
                                portfolio_value += weight
                    
                    # 백테스팅 시작(100) 기준으로 변환
                    if total_stock_value > 0:
                        portfolio_index = float((portfolio_value / total_stock_value) * 100.0)
                    else:
                        portfolio_index = 100.0
                    
                    portfolio_predictions.append(portfolio_index)
                
                print(f"[예측] 포트폴리오 예측 완료: {len(portfolio_predictions)}일 (각 주식 예측값 합산)")
        
        print(f"[예측] 포트폴리오 예측 결과 수: {len(portfolio_predictions)}")
        if portfolio_predictions:
            print(f"[예측] 포트폴리오 첫 예측값 (인덱스, 100 기준): {portfolio_predictions[0]:.2f}, 마지막 예측값 (인덱스, 100 기준): {portfolio_predictions[-1]:.2f}")
            print(f"[예측] 포트폴리오 예측 범위 (인덱스, 100 기준): {min(portfolio_predictions):.2f} ~ {max(portfolio_predictions):.2f}")
        
        # 백테스팅 마지막 값 기준으로 예측값 스케일링
        # 예측값은 백테스팅 시작(100) 기준이므로, 백테스팅 마지막 값 기준으로 변환
        if portfolio_predictions:
            # 첫 번째 예측값을 백테스팅 마지막 값으로 맞추는 스케일 팩터
            first_prediction = float(portfolio_predictions[0]) if portfolio_predictions else 100.0
            if first_prediction > 0:
                # 첫 번째 예측값을 백테스팅 마지막 값으로 맞추는 스케일 팩터
                scale_factor = float(last_portfolio_value) / first_prediction
                print(f"[예측] 스케일링: 백테스팅 마지막 값(인덱스)={last_portfolio_value:.2f}, 첫 예측값(100 기준)={first_prediction:.2f}, 스케일 팩터={scale_factor:.4f}")
                print(f"[예측] 스케일링 전 예측값 (첫 3개): {portfolio_predictions[:3]}")
                portfolio_predictions = [float(p * scale_factor) for p in portfolio_predictions]
                print(f"[예측] 스케일링 후 예측값 (첫 3개): {portfolio_predictions[:3]}")
                print(f"[예측] 스케일링 후 예측 범위 (백테스팅 마지막 기준): {min(portfolio_predictions):.2f} ~ {max(portfolio_predictions):.2f}")
        
        # 코스피200은 예측하지 않음
        kospi_predictions = []
        
        # 시나리오는 생성하지 않음
        portfolio_scenarios_daily = []
        kospi_scenarios_daily = []
        
        # 예측 결과를 날짜와 함께 저장 (numpy 타입을 Python 기본 타입으로 변환)
        for i, date_str in enumerate(prediction_dates_with_start):
            # 첫 번째 포인트는 백테스팅 마지막 값으로 설정
            if i == 0:
                portfolio_daily.append({
                    "date": date_str,  # 백테스팅 마지막 날짜 (YYYYMMDD 형식)
                    "value": float(round(last_portfolio_value, 2))
                })
                kospi_daily.append({
                    "date": date_str,  # 백테스팅 마지막 날짜 (YYYYMMDD 형식)
                    "value": float(round(last_kospi_value, 2))
                })
            else:
                # 나머지 포인트는 예측 값 사용 (인덱스 조정)
                pred_idx = i - 1
                portfolio_val = portfolio_predictions[pred_idx] if pred_idx < len(portfolio_predictions) else last_portfolio_value
                kospi_val = kospi_predictions[pred_idx] if pred_idx < len(kospi_predictions) else last_kospi_value
                portfolio_daily.append({
                    "date": date_str,  # 예측 날짜 (YYYYMMDD 형식)
                    "value": float(round(float(portfolio_val), 2))
                })
                kospi_daily.append({
                    "date": date_str,  # 예측 날짜 (YYYYMMDD 형식)
                    "value": float(round(float(kospi_val), 2))
                })
        
        return {
            "portfolio_daily": portfolio_daily,  # 평균값
            "kospi_daily": kospi_daily,  # 평균값
            "portfolio_scenarios": portfolio_scenarios_daily,  # 모든 시나리오
            "kospi_scenarios": kospi_scenarios_daily,  # 모든 시나리오
            "metadata": {
                "prediction_start_date": prediction_dates[0] if prediction_dates else None,
                "prediction_end_date": prediction_dates[-1] if prediction_dates else None,
                "n_simulations": 0,  # LSTM은 시나리오 생성 안 함
            }
        }


def get_backtesting_service(
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis)
) -> BacktestingService:
    return BacktestingService(db, redis)
