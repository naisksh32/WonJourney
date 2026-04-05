"""백테스팅 데이터 수집 모듈 (notebook 코드 기반 단순화)"""
import json
import asyncio
import aiohttp
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Set
from redis.asyncio import Redis

from app.modules.market.kis_api import get_access_token
from app.modules.heatmap import config as heatmap_config
import pytz

KST = pytz.timezone('Asia/Seoul')

# Redis 키 상수
REDIS_KEY_KOSPI200_PREFIX = "backtest:kospi200:"
REDIS_KEY_STOCK_HISTORY_PREFIX = "backtest:stock_history:"

# API 설정
MAX_RETRIES = 3
RETRY_DELAY_BASE = 1  # 지수 백오프 기본 지연 시간
API_TIMEOUT = 30  # API 타임아웃 (초)
API_CALL_DELAY = 0.2  # API 호출 간 지연 시간 (초)


async def fetch_kospi200_chunk(
    session: aiohttp.ClientSession,
    access_token: str,
    start_date: str,
    end_date: str,
    retry_count: int = 0
) -> Optional[List[Dict]]:
    """코스피200 데이터 100일 단위 조회 (단일 요청)"""
    url = f"{heatmap_config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice"
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": heatmap_config.APP_KEY,
        "appsecret": heatmap_config.APP_SECRET,
        "tr_id": "FHKUP03500100",
    }
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "U",
        "FID_INPUT_ISCD": "0001",
        "FID_INPUT_DATE_1": start_date,
        "FID_INPUT_DATE_2": end_date,
        "FID_PERIOD_DIV_CODE": "D",
    }
    
    try:
        async with session.get(url, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=API_TIMEOUT)) as res:
            res.raise_for_status()
            data = await res.json()
            
            if data.get("rt_cd") != "0":
                error_msg = data.get("msg1", "알 수 없는 오류")
                if retry_count < MAX_RETRIES - 1:
                    await asyncio.sleep(RETRY_DELAY_BASE * (2 ** retry_count))
                    return await fetch_kospi200_chunk(session, access_token, start_date, end_date, retry_count + 1)
                print(f"[백테스팅] 코스피200 조회 실패: {error_msg}")
                return None
            
            output = data.get("output2", [])
            if not output:
                return []
            
            # 데이터 변환 (8개 피처 모두 수집)
            # API는 최신일부터 과거순으로 반환
            result = []
            for item in output:
                # 코스피200 API 응답 필드 확인
                date_str = item.get("stck_bsop_date")
                close_price = float(item.get("bstp_nmix_prpr", 0))
                
                if date_str and close_price > 0:
                    # 날짜가 문자열이 아니면 문자열로 변환
                    if not isinstance(date_str, str):
                        if isinstance(date_str, datetime):
                            date_str = date_str.strftime("%Y%m%d")
                        else:
                            date_str = str(date_str)
                    
                    # YYYYMMDD 형식이 아니면 변환 시도
                    if len(date_str) != 8 or not date_str.isdigit():
                        try:
                            # YYYY-MM-DD 형식인 경우
                            if "-" in date_str:
                                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                                date_str = date_obj.strftime("%Y%m%d")
                            else:
                                continue
                        except:
                            continue
                    
                    # 8개 피처 모두 수집 (코스피200 필드명)
                    result.append({
                        "date": date_str,
                        "close": close_price,  # 호환성 유지
                        # 다중 피처 필드
                        "bstp_nmix_oprc": float(item.get("bstp_nmix_oprc", 0)),  # 시가
                        "bstp_nmix_hgpr": float(item.get("bstp_nmix_hgpr", 0)),  # 고가
                        "bstp_nmix_lwpr": float(item.get("bstp_nmix_lwpr", 0)),  # 저가
                        "bstp_nmix_prpr": float(item.get("bstp_nmix_prpr", 0)),  # 종가
                        "acml_vol": float(item.get("acml_vol", 0)),  # 거래량
                        "acml_tr_pbmn": float(item.get("acml_tr_pbmn", 0)),  # 거래대금
                        "bstp_nmix_prdy_ctrt": float(item.get("bstp_nmix_prdy_ctrt", 0)),  # 전일 대비율
                        "prdy_vrss_sign": item.get("prdy_vrss_sign", "+"),  # 전일 대비부호 (+/-)
                    })
            
            return result
            
    except Exception as e:
        if retry_count < MAX_RETRIES - 1:
            await asyncio.sleep(RETRY_DELAY_BASE * (2 ** retry_count))
            return await fetch_kospi200_chunk(session, access_token, start_date, end_date, retry_count + 1)
        print(f"[백테스팅] 코스피200 조회 오류: {e}")
        return None


async def get_kospi200_history_simple(
    start_date: datetime,
    end_date: datetime,
    redis: Optional[Redis] = None
) -> List[Dict]:
    """
    코스피200 데이터 수집 (100일 단위 병렬 수집 + 마지막 남은 날짜 처리)
    개별 주식 데이터와 맞추기 위해 한 달 더 앞당겨서 수집
    
    Args:
        start_date: 시작 날짜 (요청한 날짜)
        end_date: 종료 날짜
        redis: Redis 클라이언트 (사용하지 않음, 호환성을 위해 유지)
    
    Returns:
        [{"date": "YYYYMMDD", "close": float}, ...]
    """
    # 코스피200은 한 달 더 앞당겨서 수집 (개별 주식 날짜와 맞추기 위해)
    from datetime import timedelta
    kospi_start_date = start_date - timedelta(days=30)
    kospi_start_str = kospi_start_date.strftime("%Y%m%d")
    start_str = start_date.strftime("%Y%m%d")
    end_str = end_date.strftime("%Y%m%d")
    
    print(f"[백테스팅] 코스피200 데이터 수집 시작: {kospi_start_str} ~ {end_str} (요청: {start_str} ~ {end_str}, 한 달 앞당김)")
    
    access_token = get_access_token()
    all_data = []
    existing_dates: Set[str] = set()
    
    # 전체 기간 계산 (한 달 앞당긴 날짜 기준)
    total_days = (end_date - kospi_start_date).days + 1
    
    # 100일 단위로 청크 나누기 (노트북 방식: current_end = current_start + timedelta(days=100))
    chunks = []
    current_start = kospi_start_date
    
    while current_start <= end_date:
        current_end = current_start + timedelta(days=100)  # 노트북처럼 100일 더함
        if current_end > end_date:
            current_end = end_date
        chunks.append((current_start, current_end))
        current_start = current_end + timedelta(days=1)  # 다음 청크 시작일
    
    print(f"[백테스팅] 총 {len(chunks)}개 청크로 병렬 수집 (총 {total_days}일)")
    
    # 병렬로 100일 청크들 수집
    async with aiohttp.ClientSession() as session:
        tasks = []
        for chunk_start, chunk_end in chunks:
            chunk_start_str = chunk_start.strftime("%Y%m%d")
            chunk_end_str = chunk_end.strftime("%Y%m%d")
            task = fetch_kospi200_chunk(session, access_token, chunk_start_str, chunk_end_str)
            tasks.append((chunk_start_str, chunk_end_str, task))
        
        # 병렬 실행
        results = await asyncio.gather(*[task for _, _, task in tasks], return_exceptions=True)
        
        # 결과 수집
        for (chunk_start_str, chunk_end_str, _), result in zip(tasks, results):
            if isinstance(result, Exception):
                print(f"[백테스팅] ❌ 청크 수집 실패: {chunk_start_str} ~ {chunk_end_str} - {result}")
                continue
            
            if result:
                # 첫 번째 청크인 경우 상세 로그 (날짜순 정렬 후)
                if chunk_start_str == kospi_start_str:
                    # 날짜순 정렬 후 첫/마지막 날짜 확인
                    sorted_result = sorted(result, key=lambda x: x["date"])
                    first_date = sorted_result[0]["date"] if sorted_result else None
                    last_date = sorted_result[-1]["date"] if sorted_result else None
                    print(f"[백테스팅] 🔍 첫 번째 청크 상세: 요청 {chunk_start_str}~{chunk_end_str}, 실제 수집 {first_date}~{last_date} ({len(result)}일)")
                    # 첫 번째 청크의 처음 5개와 마지막 5개 날짜 출력
                    if len(sorted_result) > 0:
                        first_5 = [r["date"] for r in sorted_result[:5]]
                        last_5 = [r["date"] for r in sorted_result[-5:]]
                        print(f"[백테스팅] 🔍 첫 번째 청크 처음 5개 날짜: {first_5}")
                        print(f"[백테스팅] 🔍 첫 번째 청크 마지막 5개 날짜: {last_5}")
                
                # 중복 제거하며 추가
                for item in result:
                    if item["date"] not in existing_dates:
                        all_data.append(item)
                        existing_dates.add(item["date"])
                print(f"[백테스팅] ✅ 청크 수집 완료: {chunk_start_str} ~ {chunk_end_str} ({len(result)}일)")
            else:
                print(f"[백테스팅] ⚠️ 데이터 없음: {chunk_start_str} ~ {chunk_end_str}")
    
    # 날짜순 정렬
    all_data.sort(key=lambda x: x["date"])
    
    # 요청한 기간에 맞게 필터링 (요청 기간대로만 반환)
    filtered_data = [
        item for item in all_data
        if start_str <= item["date"] <= end_str
    ]
    
    # 요청한 시작일부터 데이터가 없으면 경고
    if filtered_data:
        actual_start = filtered_data[0]["date"]
        actual_end = filtered_data[-1]["date"]
        print(f"[백테스팅] 코스피200 수집 완료: {len(filtered_data)}일")
        print(f"[백테스팅] 요청 기간: {start_str} ~ {end_str}")
        print(f"[백테스팅] 실제 수집 기간: {actual_start} ~ {actual_end}")
        
        if actual_start > start_str:
            print(f"[백테스팅] ⚠️ 경고: 요청한 시작일({start_str})부터 데이터가 없습니다. API가 제공하는 최초 데이터: {actual_start}")
            # 요청한 시작일부터 데이터가 없어도 수집된 데이터는 반환 (요청 기간 내에서)
    else:
        print(f"[백테스팅] ❌ 코스피200 데이터 수집 실패: 요청 기간({start_str} ~ {end_str}) 내 데이터가 없습니다.")
    
    # 요청 기간대로만 반환 (실제 수집된 시작일이 요청 시작일보다 늦어도 요청 기간 내 데이터만 반환)
    return filtered_data


async def fetch_stock_chunk(
    session: aiohttp.ClientSession,
    access_token: str,
    asset_code: str,
    start_date: str,
    end_date: str,
    retry_count: int = 0
) -> Optional[List[Dict]]:
    """개별 주식 데이터 100일 단위 조회 (단일 요청)"""
    url = f"{heatmap_config.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
    headers = {
        "authorization": f"Bearer {access_token}",
        "appkey": heatmap_config.APP_KEY,
        "appsecret": heatmap_config.APP_SECRET,
        "tr_id": "FHKST03010100",
    }
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",
        "FID_INPUT_ISCD": asset_code.zfill(6),
        "FID_INPUT_DATE_1": start_date,
        "FID_INPUT_DATE_2": end_date,
        "FID_PERIOD_DIV_CODE": "D",
        "FID_ORG_ADJ_PRC": "0",
    }
    
    try:
        async with session.get(url, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=API_TIMEOUT)) as res:
            res.raise_for_status()
            data = await res.json()
            
            if data.get("rt_cd") != "0":
                if retry_count < MAX_RETRIES - 1:
                    await asyncio.sleep(RETRY_DELAY_BASE * (2 ** retry_count))
                    return await fetch_stock_chunk(session, access_token, asset_code, start_date, end_date, retry_count + 1)
                return None
            
            output = data.get("output2", [])
            if not output:
                return []
            
            # 데이터 변환 (12개 피처 모두 수집)
            # API는 최신일부터 과거순으로 반환하므로 reversed 불필요
            result = []
            for item in output:
                date_str = item.get("stck_bsop_date")
                close_price = float(item.get("stck_clpr", 0))
                
                if date_str and close_price > 0:
                    # 날짜 형식 변환
                    if not isinstance(date_str, str):
                        if isinstance(date_str, datetime):
                            date_str = date_str.strftime("%Y%m%d")
                        else:
                            date_str = str(date_str)
                    
                    if len(date_str) != 8 or not date_str.isdigit():
                        try:
                            if "-" in date_str:
                                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                                date_str = date_obj.strftime("%Y%m%d")
                            else:
                                continue
                        except:
                            continue
                    
                    # 12개 피처 모두 수집 (개별 주식 필드명)
                    # 필수 8개 피처
                    prdy_vrss_sign = item.get("prdy_vrss_sign", "+")
                    # prdy_vrss_sign을 숫자로 변환 (+ → 1, - → -1)
                    if prdy_vrss_sign == "+":
                        prdy_vrss_sign_num = 1
                    elif prdy_vrss_sign == "-":
                        prdy_vrss_sign_num = -1
                    else:
                        prdy_vrss_sign_num = 1
                    
                    result.append({
                        "date": date_str,
                        "close": close_price,  # 호환성 유지
                        # 필수 8개 피처
                        "stck_oprc": float(item.get("stck_oprc", 0)),  # 시가
                        "stck_hgpr": float(item.get("stck_hgpr", 0)),  # 고가
                        "stck_lwpr": float(item.get("stck_lwpr", 0)),  # 저가
                        "stck_clpr": float(item.get("stck_clpr", 0)),  # 종가
                        "acml_vol": float(item.get("acml_vol", 0)),  # 누적 거래량
                        "acml_tr_pbmn": float(item.get("acml_tr_pbmn", 0)),  # 누적 거래대금
                        "prdy_ctrt": float(item.get("prdy_ctrt", 0)),  # 전일 대비율 (%)
                        "prdy_vrss_sign": prdy_vrss_sign_num,  # 전일 대비부호 (+1/-1)
                        # 옵션 4개 피처
                        "prdy_vol": float(item.get("prdy_vol", 0)),  # 전일 거래량
                        "stck_prdy_oprc": float(item.get("stck_prdy_oprc", 0)),  # 전일 시가
                        "stck_prdy_hgpr": float(item.get("stck_prdy_hgpr", 0)),  # 전일 최고가
                        "stck_prdy_lwpr": float(item.get("stck_prdy_lwpr", 0)),  # 전일 최저가
                        # 호환성을 위한 필드명 (코스피200과 동일한 키)
                        "bstp_nmix_oprc": float(item.get("stck_oprc", 0)),
                        "bstp_nmix_hgpr": float(item.get("stck_hgpr", 0)),
                        "bstp_nmix_lwpr": float(item.get("stck_lwpr", 0)),
                        "bstp_nmix_prpr": float(item.get("stck_clpr", 0)),
                        "bstp_nmix_prdy_ctrt": float(item.get("prdy_ctrt", 0)),
                    })
            
            return result
            
    except Exception as e:
        if retry_count < MAX_RETRIES - 1:
            await asyncio.sleep(RETRY_DELAY_BASE * (2 ** retry_count))
            return await fetch_stock_chunk(session, access_token, asset_code, start_date, end_date, retry_count + 1)
        return None


async def get_stock_history_simple(
    asset_code: str,
    start_date: datetime,
    end_date: datetime,
    redis: Optional[Redis] = None,
    semaphore: Optional[asyncio.Semaphore] = None
) -> Optional[List[Dict]]:
    """
    개별 주식 데이터 수집 (notebook 방식: 100일 단위 순차 수집, 캐시 없음)
    
    Args:
        asset_code: 종목 코드
        start_date: 시작 날짜
        end_date: 종료 날짜
        redis: Redis 클라이언트 (사용하지 않음, 호환성을 위해 유지)
        semaphore: 동시성 제어 (선택)
    
    Returns:
        [{"date": "YYYYMMDD", "close": float}, ...] 또는 None
    """
    start_str = start_date.strftime("%Y%m%d")
    end_str = end_date.strftime("%Y%m%d")
    
    async def _fetch():
        access_token = get_access_token()
        all_data = []
        existing_dates: Set[str] = set()
        
        # 전체 기간 계산
        total_days = (end_date - start_date).days + 1
        
        # 100일 단위로 청크 나누기 (노트북 방식: current_end = current_start + timedelta(days=100))
        chunks = []
        current_start = start_date
        
        while current_start <= end_date:
            current_end = current_start + timedelta(days=100)  # 노트북처럼 100일 더함
            if current_end > end_date:
                current_end = end_date
            chunks.append((current_start, current_end))
            current_start = current_end + timedelta(days=1)  # 다음 청크 시작일
        
        # 병렬로 100일 청크들 수집
        async with aiohttp.ClientSession() as session:
            tasks = []
            for chunk_start, chunk_end in chunks:
                chunk_start_str = chunk_start.strftime("%Y%m%d")
                chunk_end_str = chunk_end.strftime("%Y%m%d")
                task = fetch_stock_chunk(session, access_token, asset_code, chunk_start_str, chunk_end_str)
                tasks.append((chunk_start_str, chunk_end_str, task))
            
            # 병렬 실행
            results = await asyncio.gather(*[task for _, _, task in tasks], return_exceptions=True)
            
            # 결과 수집
            for (chunk_start_str, chunk_end_str, _), result in zip(tasks, results):
                if isinstance(result, Exception):
                    continue
                
                if result:
                    # 중복 제거하며 추가
                    for item in result:
                        if item["date"] not in existing_dates:
                            all_data.append(item)
                            existing_dates.add(item["date"])
        
        # 날짜순 정렬
        all_data.sort(key=lambda x: x["date"])
        
        # 요청한 기간에 맞게 필터링
        filtered_data = [
            item for item in all_data
            if start_str <= item["date"] <= end_str
        ]
        
        return filtered_data if filtered_data else None
    
    if semaphore:
        async with semaphore:
            return await _fetch()
    else:
        return await _fetch()


async def get_all_stocks_history_parallel(
    stock_assets: List[Dict],
    start_date: datetime,
    end_date: datetime,
    redis: Optional[Redis] = None,
    max_concurrent: int = 20
) -> Dict[str, List[Dict]]:
    """
    모든 주식 데이터 병렬 수집 (notebook 방식)
    
    Args:
        stock_assets: [{"code": "005930", "weight": 0.5}, ...]
        start_date: 시작 날짜
        end_date: 종료 날짜
        redis: Redis 클라이언트 (선택)
        max_concurrent: 최대 동시 요청 수
    
    Returns:
        {"005930": [{"date": "YYYYMMDD", "close": float}, ...], ...}
    """
    if not stock_assets:
        return {}
    
    print(f"[백테스팅] 개별 주식 데이터 수집 시작: 총 {len(stock_assets)}개 종목")
    
    semaphore = asyncio.Semaphore(max_concurrent)
    tasks = []
    
    for stock in stock_assets:
        asset_code = stock.get("code")
        if not asset_code:
            continue
        
        task = get_stock_history_simple(asset_code, start_date, end_date, redis, semaphore)
        tasks.append((asset_code, task))
    
    # 병렬 실행
    results = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)
    
    stock_histories = {}
    success_count = 0
    error_count = 0
    
    for (asset_code, _), result in zip(tasks, results):
        if isinstance(result, Exception):
            error_count += 1
            print(f"[백테스팅] {asset_code} 수집 실패: {result}")
            continue
        if result:
            stock_histories[asset_code] = result
            success_count += 1
    
    print(f"[백테스팅] 개별 주식 데이터 수집 완료: 성공 {success_count}개, 실패 {error_count}개")
    
    return stock_histories

