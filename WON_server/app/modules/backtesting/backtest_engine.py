"""백테스팅 계산 엔진 (병렬 처리, Redis 캐싱, 리밸런싱 지원)"""
import os
import json
import asyncio
import aiohttp
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable, Awaitable
from collections import defaultdict
from redis.asyncio import Redis
import pytz

from app.modules.market.kis_api import get_access_token
from app.modules.heatmap import config as heatmap_config

# 한국 시간대 (KST = UTC+9)
KST = pytz.timezone('Asia/Seoul')

# 한국 기준금리 연도별 데이터 (한국은행 기준금리 기준)
YEARLY_BASE_RATE = {
    2015: 1.50, 2016: 1.25, 2017: 1.25, 2018: 1.50, 2019: 1.50,
    2020: 0.50, 2021: 0.50, 2022: 2.50, 2023: 3.25, 2024: 3.25, 2025: 3.25,
}
BOND_SPREAD = 0.5  # 연 0.5% 스프레드

# 병렬 처리 설정
MAX_CONCURRENT_REQUESTS = 20
BATCH_SIZE = 50

# Redis 키 상수
REDIS_KEY_KOSPI200_PREFIX = "backtest:kospi200:"
REDIS_KEY_STOCK_HISTORY_PREFIX = "backtest:stock_history:"
REDIS_KEY_BACKTEST_RESULT_PREFIX = "backtest:result:"

# 진행률 콜백 타입 (async 함수)
ProgressCallback = Optional[Callable[[int, int], Awaitable[None]]]


def get_base_rate_for_date(date_str: str) -> float:
    """날짜에 해당하는 기준금리 조회"""
    try:
        year = int(date_str[:4])
        if year in YEARLY_BASE_RATE:
            return YEARLY_BASE_RATE[year] / 100.0
        if year < min(YEARLY_BASE_RATE.keys()):
            return YEARLY_BASE_RATE[min(YEARLY_BASE_RATE.keys())] / 100.0
        return YEARLY_BASE_RATE[max(YEARLY_BASE_RATE.keys())] / 100.0
    except:
        return 0.0325


def get_bond_rate_for_date(date_str: str) -> float:
    """날짜에 해당하는 채권 수익률 조회"""
    base_rate = get_base_rate_for_date(date_str)
    return base_rate + (BOND_SPREAD / 100.0)


async def get_asset_listing_date(asset_code: str) -> Optional[str]:
    """자산의 상장일 조회"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"http://localhost:8000/api/v1/market/assets?asset_code={asset_code}",
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    assets = data.get("data", [])
                    if assets:
                        return assets[0].get("listing_date")
    except Exception as e:
        print(f"상장일 조회 실패 {asset_code}: {e}")
    return None


async def get_kospi200_history_async(
    days: int = 180,
    redis: Optional[Redis] = None,
    progress_callback: ProgressCallback = None
) -> List[Dict]:
    """코스피200 지수 일봉 데이터 조회 (비동기, Redis 캐싱)"""
    # 한국 시간대(KST) 기준으로 현재 날짜 가져오기 (먼저 계산)
    final_end_date = datetime.now(KST).replace(tzinfo=None)
    # 선택한 기간(년)을 연도에서 직접 빼기: (YYYY - 선택한기간) - M - D
    selected_years = days // 365
    try:
        target_start_date = final_end_date.replace(year=final_end_date.year - selected_years)
    except ValueError:
        # 윤년 2월 29일 같은 경우를 처리
        # 예: 2024-02-29에서 1년 빼면 2023-02-29가 없으므로 2023-02-28로 조정
        target_start_date = final_end_date.replace(year=final_end_date.year - selected_years, day=28)
    
    # 캐시 키에 날짜 범위 포함하여 정확한 캐시 사용
    target_start_str = target_start_date.strftime("%Y%m%d")
    target_end_str = final_end_date.strftime("%Y%m%d")
    cache_key = f"{REDIS_KEY_KOSPI200_PREFIX}{target_start_str}_{target_end_str}"
    
    # Redis 캐시 확인 (요청한 기간과 정확히 일치하는 경우만 사용)
    if redis:
        try:
            cached = await redis.get(cache_key)
            if cached:
                cached_data = json.loads(cached)
                # 캐시된 데이터의 날짜 범위 확인
                if cached_data:
                    cached_start = cached_data[0]["date"]
                    cached_end = cached_data[-1]["date"]
                    
                    # 캐시된 데이터가 요청한 기간을 포함하는지 확인
                    if cached_start <= target_start_str and cached_end >= target_end_str:
                        # 요청한 기간에 맞게 필터링
                        filtered_cached = [
                            item for item in cached_data
                            if target_start_str <= item["date"] <= target_end_str
                        ]
                        print(f"[백테스팅] 코스피200 데이터 Redis 캐시 사용 ({len(filtered_cached)}일, 원본: {len(cached_data)}일, 범위: {cached_start}~{cached_end})")
                        if progress_callback:
                            await progress_callback(1, 1)
                        return filtered_cached
                    else:
                        print(f"[백테스팅] 캐시 데이터 범위 불일치 (캐시: {cached_start}~{cached_end}, 요청: {target_start_str}~{target_end_str}), 새로 수집")
        except Exception as e:
            print(f"Redis 코스피200 조회 오류: {e}")
    
    access_token = get_access_token()
    url = f"{heatmap_config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice"
    
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": heatmap_config.APP_KEY,
        "appsecret": heatmap_config.APP_SECRET,
        "tr_id": "FHKUP03500100",
    }
    
    all_history = []
    current_end = final_end_date
    max_iterations = max(10, (days // 100) + 5)
    iteration = 0
    
    # 코스피200 데이터 수집 시작
    print(f"[백테스팅] 코스피200 요청 기간: {target_start_date.strftime('%Y%m%d')} ~ {final_end_date.strftime('%Y%m%d')} ({days}일, {selected_years}년)")
    print(f"[백테스팅] 현재 날짜: {final_end_date.strftime('%Y-%m-%d %H:%M:%S')}, 시작 날짜: {target_start_date.strftime('%Y-%m-%d')}")
    
    async with aiohttp.ClientSession() as session:
        while iteration < max_iterations:
            end_date_str = current_end.strftime("%Y%m%d")
            # 각 반복에서 요청할 시작일: 현재 종료일에서 100일 전
            # API는 한 번에 최대 100일 정도의 데이터만 제공하므로, 항상 100일 단위로 요청
            iter_start_date = current_end - timedelta(days=100)
            # 단, target_start_date보다 이전으로는 가지 않음
            if iter_start_date < target_start_date:
                iter_start_date = target_start_date
            start_date_str = iter_start_date.strftime("%Y%m%d")
            
            # 디버깅: 각 반복에서 요청하는 날짜 범위 출력
            print(f"[백테스팅] API 호출 #{iteration + 1}: {start_date_str} ~ {end_date_str} (목표 시작일: {target_start_date.strftime('%Y%m%d')})")
            
            params = {
                "FID_COND_MRKT_DIV_CODE": "U",
                "FID_INPUT_ISCD": "0001",
                "FID_INPUT_DATE_1": start_date_str,
                "FID_INPUT_DATE_2": end_date_str,
                "FID_PERIOD_DIV_CODE": "D",
            }
            
            # 재시도 로직 (최대 3번)
            retry_count = 0
            max_retries = 3
            success = False
            
            while retry_count < max_retries and not success:
                try:
                    async with session.get(url, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=30)) as res:
                        res.raise_for_status()
                        data = await res.json()
                        
                        if data.get("rt_cd") != "0":
                            error_msg = data.get("msg1", "알 수 없는 오류")
                            print(f"[백테스팅] 코스피200 조회 실패 (반복 #{iteration + 1}, 재시도 {retry_count + 1}/{max_retries}): {error_msg}, 응답 코드: {data.get('rt_cd')}")
                            if retry_count < max_retries - 1:
                                await asyncio.sleep(2 ** retry_count)  # 지수 백오프
                                retry_count += 1
                                continue
                            else:
                                break
                        
                        output = data.get("output2", [])
                        if not output:
                            print(f"[백테스팅] 코스피200 조회 결과 없음 (반복 #{iteration + 1}): output2가 비어있습니다.")
                            break
                        
                        # 중복 제거를 위한 set 사용
                        existing_dates = {item["date"] for item in all_history}
                        new_items_count = 0
                        
                        for item in reversed(output):
                            date_str = item.get("stck_bsop_date")
                            if date_str not in existing_dates:
                                close_price = float(item.get("bstp_nmix_prpr", 0))
                                all_history.append({"date": date_str, "close": close_price})
                                existing_dates.add(date_str)
                                new_items_count += 1
                        
                        if new_items_count == 0:
                            # 새로운 데이터가 없으면 중단
                            print(f"[백테스팅] 새로운 데이터 없음, 수집 완료")
                            success = True
                            iteration = max_iterations  # 외부 루프 종료를 위해 iteration을 max_iterations로 설정
                            break
                        
                        oldest_date_str = output[-1].get("stck_bsop_date")
                        oldest_date = datetime.strptime(oldest_date_str, "%Y%m%d")
                        
                        print(f"[백테스팅] 수집된 데이터: {new_items_count}일 (가장 오래된 날짜: {oldest_date_str})")
                        
                        # 목표 시작일까지 도달했는지 확인
                        if oldest_date <= target_start_date:
                            print(f"[백테스팅] 목표 시작일 도달: {oldest_date_str} <= {target_start_date.strftime('%Y%m%d')}")
                            success = True
                            iteration = max_iterations  # 외부 루프 종료를 위해 iteration을 max_iterations로 설정
                            break
                        
                        # 다음 반복을 위해 current_end를 oldest_date 이전으로 설정
                        # 하지만 target_start_date보다 이전으로는 가지 않음
                        next_end = oldest_date - timedelta(days=1)
                        if next_end < target_start_date:
                            # target_start_date까지 도달했으므로 종료
                            print(f"[백테스팅] 목표 시작일까지 수집 완료")
                            success = True
                            iteration = max_iterations  # 외부 루프 종료를 위해 iteration을 max_iterations로 설정
                            break
                        else:
                            current_end = next_end
                        
                        success = True
                        iteration += 1
                        
                        await asyncio.sleep(0.2)  # API 호출 간격 증가
                        
                except Exception as e:
                    print(f"[백테스팅] 코스피200 조회 오류 (반복 #{iteration + 1}, 재시도 {retry_count + 1}/{max_retries}): {e}")
                    if retry_count < max_retries - 1:
                        wait_time = 2 ** retry_count  # 지수 백오프: 1초, 2초, 4초
                        print(f"[백테스팅] {wait_time}초 후 재시도...")
                        await asyncio.sleep(wait_time)
                        retry_count += 1
                        continue
                    else:
                        # 모든 재시도 실패
                        print(f"[백테스팅] 코스피200 조회 최종 실패: 모든 재시도 실패")
                        # 기존에 수집한 데이터가 있으면 계속 진행
                        if all_history:
                            print(f"[백테스팅] 기존 수집 데이터 {len(all_history)}일 사용하여 계속 진행")
                            break
                        else:
                            # 데이터가 없으면 에러 반환
                            return []
            
            if not success:
                break
    
    all_history.sort(key=lambda x: x["date"])
    
    print(f"[백테스팅] 코스피200 수집 완료: 총 {len(all_history)}일의 데이터")
    
    # 요청한 기간에 맞게 정확히 필터링 (요청한 시작일부터 종료일까지)
    # 요청한 기간의 데이터가 없어도 요청한 기간을 유지
    original_target_start_date = target_start_date  # 원래 요청한 시작일 보존
    target_start_str = original_target_start_date.strftime("%Y%m%d")
    target_end_str = final_end_date.strftime("%Y%m%d")
    
    filtered_history = [
        item for item in all_history 
        if target_start_str <= item["date"] <= target_end_str
    ]
    
    # 실제로 가져온 데이터의 시작 날짜 확인
    if filtered_history:
        actual_start_date_str = filtered_history[0]["date"]
        actual_start_date = datetime.strptime(actual_start_date_str, "%Y%m%d")
        
        if actual_start_date > original_target_start_date:
            print(f"[백테스팅] ⚠️ 요청 기간: {target_start_str} ~ {target_end_str}, "
                  f"실제 수집된 기간: {actual_start_date_str} ~ {filtered_history[-1]['date']} "
                  f"(API가 요청한 시작일 이전 데이터를 제공하지 못함)")
        else:
            print(f"[백테스팅] ✅ 요청 기간대로 데이터 수집 완료: {target_start_str} ~ {target_end_str} ({len(filtered_history)}일)")
    else:
        print(f"[백테스팅] ⚠️ 요청 기간: {target_start_str} ~ {target_end_str}, "
              f"수집된 데이터 범위: {all_history[0]['date'] if all_history else 'N/A'} ~ {all_history[-1]['date'] if all_history else 'N/A'}")
        print(f"[백테스팅] 요청한 기간의 데이터가 없습니다. 수집된 데이터가 있으면 사용합니다.")
        # 요청한 기간의 데이터가 없으면 수집된 모든 데이터 사용
        if all_history:
            filtered_history = all_history
            print(f"[백테스팅] 수집된 전체 데이터 사용: {len(filtered_history)}일")
        else:
            print(f"[백테스팅] ❌ 코스피200 데이터 수집 실패: 데이터가 없습니다.")
            return []
    
    # Redis에 캐싱 (7일 TTL)
    if redis and filtered_history:
        try:
            await redis.setex(
                cache_key,
                7 * 24 * 60 * 60,
                json.dumps(filtered_history)
            )
        except Exception as e:
            print(f"Redis 코스피200 저장 오류: {e}")
    
    # 코스피200 데이터 수집 완료
    if progress_callback:
        await progress_callback(1, 1)
    
    return filtered_history


async def get_stock_history_async(
    asset_code: str,
    start_date: str,
    end_date: str,
    access_token: str,
    session: aiohttp.ClientSession,
    semaphore: asyncio.Semaphore,
    redis: Optional[Redis] = None
) -> Optional[List[Dict]]:
    """개별 주식 일봉 데이터 조회 (비동기, Redis 캐싱)"""
    cache_key = f"{REDIS_KEY_STOCK_HISTORY_PREFIX}{asset_code}:{start_date}:{end_date}"
    
    # Redis 캐시 확인
    if redis:
        try:
            cached = await redis.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception:
            pass
    
    async with semaphore:
        url = f"{heatmap_config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
        headers = {
            "authorization": f"Bearer {access_token}",
            "appkey": heatmap_config.APP_KEY,
            "appsecret": heatmap_config.APP_SECRET,
            "tr_id": "FHKST03010100",
        }
        
        final_end_date = datetime.strptime(end_date, "%Y%m%d")
        target_start_date = datetime.strptime(start_date, "%Y%m%d")
        
        all_history = []
        current_end = final_end_date
        period_days = (final_end_date - target_start_date).days
        max_iterations = max(10, (period_days // 100) + 5)
        iteration = 0
        
        while iteration < max_iterations:
            end_date_str = current_end.strftime("%Y%m%d")
            # 각 반복에서 요청할 시작일: 현재 종료일에서 100일 전
            # API는 한 번에 최대 100건까지 제공하므로, 항상 100일 단위로 요청
            iter_start_date = current_end - timedelta(days=100)
            # 단, target_start_date보다 이전으로는 가지 않음
            if iter_start_date < target_start_date:
                iter_start_date = target_start_date
            start_date_str = iter_start_date.strftime("%Y%m%d")
            
            params = {
                "FID_COND_MRKT_DIV_CODE": "J",
                "FID_INPUT_ISCD": asset_code.zfill(6),
                "FID_INPUT_DATE_1": start_date_str,
                "FID_INPUT_DATE_2": end_date_str,
                "FID_PERIOD_DIV_CODE": "D",
                "FID_ORG_ADJ_PRC": "0",
            }
            
            try:
                async with session.get(url, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=10)) as res:
                    res.raise_for_status()
                    data = await res.json()
                    
                    if data.get("rt_cd") != "0":
                        break
                    
                    output = data.get("output2", [])
                    if not output:
                        break
                    
                    # 중복 제거를 위한 set 사용
                    existing_dates = {item["date"] for item in all_history}
                    new_items_count = 0
                    
                    for item in reversed(output):
                        date_str = item.get("stck_bsop_date")
                        if date_str not in existing_dates:
                            close_price = float(item.get("stck_clpr", 0))
                            all_history.append({"date": date_str, "close": close_price})
                            existing_dates.add(date_str)
                            new_items_count += 1
                    
                    if new_items_count == 0:
                        # 새로운 데이터가 없으면 중단
                        break
                    
                    oldest_date_str = output[-1].get("stck_bsop_date")
                    oldest_date = datetime.strptime(oldest_date_str, "%Y%m%d")
                    
                    if oldest_date <= target_start_date:
                        break
                    
                    current_end = oldest_date - timedelta(days=1)
                    iteration += 1
                    
                    await asyncio.sleep(0.1)
                    
            except Exception:
                break
        
        all_history.sort(key=lambda x: x["date"])
        
        # 실제로 가져온 데이터의 시작 날짜 확인
        if all_history:
            actual_start_date_str = all_history[0]["date"]
            actual_start_date = datetime.strptime(actual_start_date_str, "%Y%m%d")
            
            # 요청한 시작 날짜가 실제 데이터 시작 날짜보다 이전이면, 실제 데이터 시작 날짜부터 사용
            if actual_start_date > target_start_date:
                target_start_date = actual_start_date
        
        target_start_str = target_start_date.strftime("%Y%m%d")
        filtered_history = [item for item in all_history if item["date"] >= target_start_str]
        
        # Redis에 캐싱 (7일 TTL)
        if redis and filtered_history:
            try:
                await redis.setex(
                    cache_key,
                    7 * 24 * 60 * 60,
                    json.dumps(filtered_history)
                )
            except Exception:
                pass
        
        return filtered_history if filtered_history else None


async def get_all_stock_histories_async(
    stock_assets: List[Dict],
    start_date: str,
    end_date: str,
    redis: Optional[Redis] = None,
    progress_callback: ProgressCallback = None
) -> Dict[str, List[Dict]]:
    """모든 주식/ETF의 가격 데이터를 병렬로 수집"""
    if not stock_assets:
        return {}
    
    print(f"[백테스팅] 개별 주식 데이터 수집 시작: 총 {len(stock_assets)}개 종목")
    print(f"[백테스팅] 동시 요청 제한: {MAX_CONCURRENT_REQUESTS}개, 배치 크기: {BATCH_SIZE}개")
    
    access_token = get_access_token()
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    stock_histories = {}
    
    # 주식/ETF 가격 데이터 병렬 수집 시작
    
    async with aiohttp.ClientSession() as session:
        tasks = []
        for stock in stock_assets:
            asset_code = stock.get("code")
            if not asset_code:
                continue
            
            task = get_stock_history_async(
                asset_code, start_date, end_date, access_token, session, semaphore, redis
            )
            tasks.append((asset_code, task))
        
        total_tasks = len(tasks)
        print(f"[백테스팅] 총 {total_tasks}개 종목의 데이터 수집 작업 생성 완료")
        
        # 배치 단위로 처리
        batch_num = 0
        for batch_start in range(0, len(tasks), BATCH_SIZE):
            batch_end = min(batch_start + BATCH_SIZE, len(tasks))
            batch = tasks[batch_start:batch_end]
            batch_num += 1
            
            print(f"[백테스팅] 배치 #{batch_num} 처리 중: {batch_start + 1}~{batch_end}/{total_tasks} 종목")
            
            results = await asyncio.gather(*[task for _, task in batch], return_exceptions=True)
            
            success_count = 0
            error_count = 0
            for (asset_code, _), result in zip(batch, results):
                if isinstance(result, Exception):
                    error_count += 1
                    continue
                if result:
                    stock_histories[asset_code] = result
                    success_count += 1
            
            print(f"[백테스팅] 배치 #{batch_num} 완료: 성공 {success_count}개, 실패 {error_count}개")
            
            # 진행률 업데이트
            if progress_callback:
                await progress_callback(batch_end, len(tasks))
    
    print(f"[백테스팅] 개별 주식 데이터 수집 완료: 총 {len(stock_histories)}개 종목의 데이터 수집 성공")
    return stock_histories


async def calculate_portfolio_backtest_async(
    assets: List[Dict],
    days: int = 180,
    rebalancing_period: str = "none",
    redis: Optional[Redis] = None,
    progress_callback: ProgressCallback = None
) -> Dict:
    """
    포트폴리오 백테스팅 계산 (비동기, 병렬 처리, Redis 캐싱, 리밸런싱 지원)
    
    Args:
        assets: 포트폴리오 자산 목록
        days: 백테스팅 기간 (일)
        rebalancing_period: 리밸런싱 주기 (none, monthly, quarterly, yearly)
        redis: Redis 클라이언트 (선택)
        progress_callback: 진행률 콜백 함수 (current, total)
    """
    # 결과 캐시 키 생성
    cache_key = f"{REDIS_KEY_BACKTEST_RESULT_PREFIX}{hash(json.dumps(assets, sort_keys=True))}:{days}:{rebalancing_period}"
    
    # Redis 캐시 확인
    if redis:
        try:
            cached = await redis.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception:
            pass
    
    # 1단계: 사용자가 선택한 기간 계산 (한국 시간대 기준)
    # 한국 시간대(KST) 기준으로 현재 날짜 가져오기
    kst_now = datetime.now(KST)
    final_end_date = kst_now.replace(tzinfo=None)
    # 선택한 기간(년)을 연도에서 직접 빼기: (YYYY - 선택한기간) - M - D
    selected_years = days // 365
    try:
        target_start_date = final_end_date.replace(year=final_end_date.year - selected_years)
    except ValueError:
        # 윤년 2월 29일 같은 경우를 처리
        # 예: 2024-02-29에서 1년 빼면 2023-02-29가 없으므로 2023-02-28로 조정
        target_start_date = final_end_date.replace(year=final_end_date.year - selected_years, day=28)
    start_date = target_start_date.date()
    
    print(f"[백테스팅] 계산된 기간: {start_date.strftime('%Y%m%d')} ~ {final_end_date.strftime('%Y%m%d')} ({days}일, {selected_years}년)")
    print(f"[백테스팅] 현재 날짜: {final_end_date.strftime('%Y-%m-%d %H:%M:%S')}, 시작 날짜: {target_start_date.strftime('%Y-%m-%d')}")
    
    # 2단계: 상장일 기준으로 자산 필터링 (계산된 기간에 상장되지 않은 항목 제외)
    if progress_callback:
        await progress_callback(0, 10)
    
    filtered_assets = []
    excluded_assets = []
    excluded_asset_info = []  # 제외된 자산의 정보 (이름, 금액)
    
    for asset in assets:
        asset_code = asset.get("asset_code") if isinstance(asset, dict) else getattr(asset, 'asset_code', None)
        asset_name = asset.get("asset_name") if isinstance(asset, dict) else getattr(asset, 'asset_name', asset_code or "알 수 없음")
        asset_type = asset.get("asset_type") if isinstance(asset, dict) else getattr(asset, 'asset_type', "")
        asset_amount = asset.get("purchase_price", 0) * asset.get("quantity", 0)
        
        # 현금은 항상 포함
        if asset_type == "CH":
            filtered_assets.append(asset)
            continue
        
        # 상장일 확인
        listing_date = asset.get("listing_date") if isinstance(asset, dict) else getattr(asset, 'listing_date', None)
        # 상장일이 없을 때만 API 호출 (순환 요청 방지 및 성능 개선)
        if not listing_date and asset_code:
            listing_date = await get_asset_listing_date(asset_code)
        
        # 상장일이 없으면 제외
        if not listing_date:
            excluded_assets.append(asset_name)
            excluded_asset_info.append({
                "name": asset_name,
                "amount": asset_amount
            })
            continue
        
        # 상장일이 계산된 기간 시작일보다 늦으면 제외
        try:
            if isinstance(listing_date, str):
                listing_date_obj = datetime.fromisoformat(listing_date.split('T')[0]).date()
            else:
                listing_date_obj = listing_date
            
            if listing_date_obj > start_date:
                excluded_assets.append(asset_name)
                excluded_asset_info.append({
                    "name": asset_name,
                    "amount": asset_amount
                })
                continue
        except Exception:
            excluded_assets.append(asset_name)
            excluded_asset_info.append({
                "name": asset_name,
                "amount": asset_amount
            })
            continue
        
        # 필터링 통과한 자산 추가
        filtered_assets.append(asset)
    
    print(f"[백테스팅] 자산 필터링 완료: 전체 {len(assets)}개 중 {len(filtered_assets)}개 포함, {len(excluded_assets)}개 제외")
    
    # 3단계: 코스피200 데이터 수집 (계산된 기간 기준)
    if progress_callback:
        await progress_callback(1, 10)
    
    async def kospi_progress_callback(c: int, t: int):
        if progress_callback:
            await progress_callback(2, 10)
    
    kospi_data = await get_kospi200_history_async(days, redis, kospi_progress_callback)
    
    if not kospi_data:
        return {
            "kospi_monthly": [],
            "kospi_daily": [],
            "portfolio_monthly": [],
            "portfolio_daily": [],
            "metadata": {
                "excluded_assets": excluded_assets,
                "filtered_count": len(filtered_assets),
                "total_count": len(assets),
                "excluded_amount": sum(info["amount"] for info in excluded_asset_info),
                "actual_budget": sum(a.get("purchase_price", 0) * a.get("quantity", 0) for a in filtered_assets)
            }
        }
    
    # 코스피200 데이터의 실제 시작 날짜 확인
    actual_kospi_start_date_str = kospi_data[0]["date"]
    actual_kospi_start_date = datetime.strptime(actual_kospi_start_date_str, "%Y%m%d").date()
    
    # 요청한 기간에 맞게 필터링 (요청한 시작일부터 종료일까지)
    # 요청한 기간의 데이터가 없어도 요청한 기간을 유지
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = final_end_date.strftime("%Y%m%d")
    
    filtered_kospi_data = [
        item for item in kospi_data 
        if start_date_str <= item["date"] <= end_date_str
    ]
    
    if filtered_kospi_data:
        kospi_data = filtered_kospi_data
        if actual_kospi_start_date > start_date:
            print(f"[백테스팅] ⚠️ 요청 기간: {start_date_str} ~ {end_date_str}, "
                  f"실제 코스피200 데이터 기간: {actual_kospi_start_date_str} ~ {kospi_data[-1]['date']} "
                  f"(API가 요청한 시작일 이전 데이터를 제공하지 못함, {len(kospi_data)}일 사용)")
        else:
            print(f"[백테스팅] ✅ 요청 기간대로 코스피200 데이터 수집 완료: {kospi_data[0]['date']} ~ {kospi_data[-1]['date']} ({len(kospi_data)}일)")
    else:
        # 요청한 기간의 데이터가 없으면 수집된 모든 데이터 사용
        print(f"[백테스팅] ⚠️ 요청 기간: {start_date_str} ~ {end_date_str}, "
              f"수집된 데이터 범위: {actual_kospi_start_date_str} ~ {kospi_data[-1]['date']}")
        print(f"[백테스팅] 요청한 기간의 데이터가 없지만 수집된 데이터 사용: {len(kospi_data)}일")
    
    # 4단계: 코스피200 기준값 및 일별/월별 데이터 계산
    if progress_callback:
        await progress_callback(3, 10)
    
    kospi_base = kospi_data[0]["close"]
    
    kospi_daily_returns = []
    for item in kospi_data:
        value = (item["close"] / kospi_base) * 100
        kospi_daily_returns.append({"date": item["date"], "value": round(value, 2)})
    
    monthly_kospi_data = {}
    for item in kospi_data:
        month_key = item["date"][:6]
        if month_key not in monthly_kospi_data:
            monthly_kospi_data[month_key] = []
        monthly_kospi_data[month_key].append(item)
    
    months = sorted(monthly_kospi_data.keys())
    
    kospi_monthly_returns = []
    for month in months:
        month_data = monthly_kospi_data[month]
        month_close = month_data[-1]["close"]
        value = (month_close / kospi_base) * 100
        kospi_monthly_returns.append({"date": month_data[-1]["date"], "value": round(value, 2)})
    
    # 포트폴리오 초기 비율 계산
    total_amount = sum(a.get("purchase_price", 0) * a.get("quantity", 0) for a in filtered_assets)
    
    # 제외된 자산의 총 금액 계산
    excluded_amount = sum(info["amount"] for info in excluded_asset_info)
    
    # metadata 업데이트 (실제 백테스팅 금액 포함)
    metadata = {
        "excluded_assets": excluded_assets,
        "filtered_count": len(filtered_assets),
        "total_count": len(assets),
        "excluded_amount": excluded_amount,  # 제외된 자산의 총 금액
        "actual_budget": total_amount  # 실제 백테스팅에 사용된 금액
    }
    
    if total_amount == 0:
        return {
            "kospi_monthly": kospi_monthly_returns,
            "kospi_daily": kospi_daily_returns,
            "portfolio_monthly": [],
            "portfolio_daily": [],
            "metadata": metadata
        }
    
    asset_weights = {}
    stock_assets = []
    bond_assets = []
    cash_assets = []
    
    for asset in filtered_assets:
        asset_type = asset.get("asset_type")
        amount = asset.get("purchase_price", 0) * asset.get("quantity", 0)
        weight = amount / total_amount
        
        if asset_type in ["ST", "EF"]:
            stock_assets.append({
                "code": asset.get("asset_code"),
                "weight": weight,
                "purchase_price": asset.get("purchase_price", 0),
            })
        elif asset_type == "BD":
            bond_assets.append({"weight": weight})
        elif asset_type == "CH":
            cash_assets.append({"weight": weight})
        
        asset_weights[asset_type] = asset_weights.get(asset_type, 0) + weight
    
    # 개별 주식/ETF 가격 데이터 수집 (병렬)
    # 각 주식은 상장일이 다르므로, KOSPI200 데이터 시작 날짜부터가 아니라
    # 각 주식의 실제 사용 가능한 데이터 시작 날짜를 확인하여 수집
    if progress_callback:
        await progress_callback(4, 10)
    
    # 요청한 기간을 기준으로 개별 주식 데이터 수집
    # 요청한 시작일부터 종료일까지 수집 (API가 제공하지 못하는 기간도 포함)
    start_date_str = start_date.strftime("%Y%m%d")  # 요청한 시작일 사용
    end_date_str = final_end_date.strftime("%Y%m%d")  # 요청한 종료일 사용
    
    async def stock_progress_callback(c: int, t: int):
        if progress_callback:
            await progress_callback(4 + int((c / t) * 4), 10)
    
    stock_histories = {}
    if stock_assets:
        stock_histories = await get_all_stock_histories_async(
            stock_assets, start_date_str, end_date_str, redis,
            stock_progress_callback
        )
    
    if progress_callback:
        await progress_callback(8, 10)
    
    # 날짜별로 주식 가격을 매핑
    stock_prices_by_date = defaultdict(dict)
    for asset_code, history in stock_histories.items():
        for item in history:
            date_str = item["date"]
            stock_prices_by_date[date_str][asset_code] = item["close"]
    
    stock_prev_prices = {}
    kospi_fallback_weight = 0.0
    individual_stock_weight = 0.0
    
    for stock in stock_assets:
        asset_code = stock["code"]
        if asset_code in stock_histories and stock_histories[asset_code]:
            individual_stock_weight += stock["weight"]
            first_date = stock_histories[asset_code][0]["date"]
            if first_date in stock_prices_by_date and asset_code in stock_prices_by_date[first_date]:
                stock_prev_prices[asset_code] = stock_prices_by_date[first_date][asset_code]
        else:
            kospi_fallback_weight += stock["weight"]
    
    # 일별 포트폴리오 계산
    portfolio_daily_returns = []
    portfolio_daily_value = 100.0
    prev_daily_close = kospi_data[0]["close"]
    
    # 리밸런싱을 위한 초기 비중 저장
    initial_weights = {
        "stock": asset_weights.get("ST", 0) + asset_weights.get("EF", 0),
        "bond": asset_weights.get("BD", 0),
        "cash": asset_weights.get("CH", 0),
    }
    current_weights = initial_weights.copy()
    last_rebalance_date = None  # 마지막 리밸런싱 날짜 (YYYYMMDD 형식)
    rebalance_dates = []  # 리밸런싱이 발생한 날짜 목록 (프론트엔드 표시용)
    
    # 리밸런싱을 위한 각 자산별 가치 추적
    stock_value = initial_weights["stock"] * 100.0  # 초기 주식 가치
    bond_value = initial_weights["bond"] * 100.0    # 초기 채권 가치
    cash_value = initial_weights["cash"] * 100.0    # 초기 현금 가치
    
    # 리밸런싱 필요 여부 확인
    enable_rebalancing = rebalancing_period != "none"
    
    # 5단계: 계산된 기간에 리밸런싱 적용하여 일별 포트폴리오 계산
    for idx, item in enumerate(kospi_data):
        date_str = item["date"]
        curr_close = item["close"]
        kospi_daily_change = (curr_close - prev_daily_close) / prev_daily_close if prev_daily_close > 0 else 0.0
        
        # 리밸런싱 체크 (주기에 따라)
        should_rebalance = False
        if enable_rebalancing:
            if rebalancing_period == "monthly":
                # 매 월: 월이 바뀔 때 리밸런싱 (매월 첫 거래일)
                current_month = date_str[:6]  # YYYYMM 형식
                if last_rebalance_date is None or current_month != last_rebalance_date[:6]:
                    should_rebalance = True
            elif rebalancing_period == "quarterly":
                # 매 분기: 분기 말일(3월, 6월, 9월, 12월)의 첫 거래일에 리밸런싱
                # 분기: Q1(1-3월), Q2(4-6월), Q3(7-9월), Q4(10-12월)
                # 분기 말일: 3월, 6월, 9월, 12월
                current_month = int(date_str[4:6])
                if current_month in [3, 6, 9, 12]:
                    # 해당 월의 첫 거래일인지 확인 (이전 리밸런싱 날짜와 같은 월이 아니면 첫 거래일)
                    if last_rebalance_date is None or last_rebalance_date[:6] != date_str[:6]:
                        should_rebalance = True
            elif rebalancing_period == "yearly":
                # 매 년: 1월의 첫 거래일에 리밸런싱
                current_month = int(date_str[4:6])
                if current_month == 1:
                    # 1월의 첫 거래일인지 확인 (이전 리밸런싱 날짜와 같은 연도가 아니면 첫 거래일)
                    if last_rebalance_date is None or last_rebalance_date[:4] != date_str[:4]:
                        should_rebalance = True
            
            if should_rebalance:
                # 리밸런싱: 현재 포트폴리오 가치를 초기 비중에 맞춰 재조정
                if last_rebalance_date is not None:  # 첫 리밸런싱이 아닌 경우에만 실행
                    # 현재 총 포트폴리오 가치
                    total_value = stock_value + bond_value + cash_value
                    # 초기 비중에 맞춰 재조정
                    stock_value = total_value * initial_weights["stock"]
                    bond_value = total_value * initial_weights["bond"]
                    cash_value = total_value * initial_weights["cash"]
                    # 포트폴리오 가치도 재조정된 값으로 업데이트
                    portfolio_daily_value = total_value
                
                current_weights = initial_weights.copy()
                last_rebalance_date = date_str
                # 리밸런싱 날짜 저장 (프론트엔드 표시용)
                rebalance_dates.append(date_str)
        
        # 개별 주식 수익률 계산
        stock_daily_return = 0.0
        if individual_stock_weight > 0 and current_weights["stock"] > 0:
            for stock in stock_assets:
                asset_code = stock["code"]
                weight = stock["weight"]
                
                if asset_code in stock_histories and asset_code in stock_prev_prices:
                    if date_str in stock_prices_by_date and asset_code in stock_prices_by_date[date_str]:
                        current_price = stock_prices_by_date[date_str][asset_code]
                        prev_price = stock_prev_prices[asset_code]
                        
                        if prev_price > 0:
                            stock_daily_change = (current_price - prev_price) / prev_price
                            stock_daily_return += (weight / individual_stock_weight) * stock_daily_change
                            stock_prev_prices[asset_code] = current_price
                        else:
                            stock_daily_return += (weight / individual_stock_weight) * kospi_daily_change
                    else:
                        stock_daily_return += (weight / individual_stock_weight) * kospi_daily_change
        
        base_rate = get_base_rate_for_date(date_str)
        bond_rate = get_bond_rate_for_date(date_str)
        daily_cash_rate = base_rate / 365.0
        daily_bond_rate = bond_rate / 365.0
        
        # 리밸런싱 적용 시 현재 비중 사용, 아니면 초기 비중 사용
        stock_weight = current_weights["stock"] if enable_rebalancing else initial_weights["stock"]
        bond_weight = current_weights["bond"] if enable_rebalancing else initial_weights["bond"]
        cash_weight = current_weights["cash"] if enable_rebalancing else initial_weights["cash"]
        
        # 주식 수익률 계산 (개별 주식 + 코스피200 폴백)
        stock_total_return = 0.0
        if stock_weight > 0:
            if individual_stock_weight > 0:
                stock_total_return = (individual_stock_weight * stock_daily_return + kospi_fallback_weight * kospi_daily_change) / (individual_stock_weight + kospi_fallback_weight) if (individual_stock_weight + kospi_fallback_weight) > 0 else kospi_daily_change
            else:
                stock_total_return = kospi_daily_change
        
        # 포트폴리오 일별 수익률 계산
        # 리밸런싱 적용 시 각 자산별 가치를 추적하여 계산
        if enable_rebalancing:
            # 각 자산별 일일 수익률 적용
            stock_value = stock_value * (1 + stock_total_return) if stock_weight > 0 else stock_value
            bond_value = bond_value * (1 + daily_bond_rate) if bond_weight > 0 else bond_value
            cash_value = cash_value * (1 + daily_cash_rate) if cash_weight > 0 else cash_value
            
            # 총 포트폴리오 가치 업데이트
            portfolio_daily_value = stock_value + bond_value + cash_value
        else:
            # 리밸런싱 미적용 시 기존 방식 사용
            daily_change = (
                stock_weight * stock_total_return +
                bond_weight * daily_bond_rate +
                cash_weight * daily_cash_rate
            )
            portfolio_daily_value = portfolio_daily_value * (1 + daily_change)
        
        portfolio_daily_returns.append({"date": date_str, "value": round(portfolio_daily_value, 2)})
        
        prev_daily_close = curr_close
    
    # 월별 포트폴리오 계산
    if progress_callback:
        await progress_callback(9, 10)
    
    monthly_portfolio_data = {}
    for item in portfolio_daily_returns:
        month_key = item["date"][:6]
        if month_key not in monthly_portfolio_data:
            monthly_portfolio_data[month_key] = []
        monthly_portfolio_data[month_key].append(item)
    
    portfolio_monthly_returns = []
    for month in months:
        if month in monthly_portfolio_data and monthly_portfolio_data[month]:
            month_data = monthly_portfolio_data[month]
            month_end_value = month_data[-1]["value"]
            portfolio_monthly_returns.append({"date": month_data[-1]["date"], "value": round(month_end_value, 2)})
    
    result = {
        "kospi_monthly": kospi_monthly_returns,
        "kospi_daily": kospi_daily_returns,
        "portfolio_monthly": portfolio_monthly_returns,
        "portfolio_daily": portfolio_daily_returns,
        "metadata": {
            **metadata,
            "rebalance_dates": rebalance_dates,  # 리밸런싱 날짜 목록 추가
            "requested_start_date": target_start_date.strftime("%Y%m%d"),  # 요청한 시작 날짜
            "requested_end_date": final_end_date.strftime("%Y%m%d"),  # 요청한 종료 날짜
            "actual_start_date": kospi_data[0]["date"] if kospi_data else None,  # 실제 수집된 시작 날짜
            "actual_end_date": kospi_data[-1]["date"] if kospi_data else None,  # 실제 수집된 종료 날짜
        },
    }
    
    # Redis에 결과 캐싱 (1일 TTL)
    if redis:
        try:
            await redis.setex(cache_key, 24 * 60 * 60, json.dumps(result))
        except Exception:
            pass
    
    if progress_callback:
        await progress_callback(10, 10)
    
    return result


# 하위 호환성을 위한 동기 함수 (기존 코드와의 호환성 유지)
def calculate_portfolio_backtest(assets: List[Dict], days: int = 180) -> Dict:
    """동기 버전 (하위 호환성)"""
    import asyncio
    return asyncio.run(calculate_portfolio_backtest_async(assets, days, "none", None, None))
