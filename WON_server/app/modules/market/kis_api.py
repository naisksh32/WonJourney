"""KIS API 공통 함수"""
import os
import requests
import time
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from app.core.config import settings


def safe_float(value: any, default: float = 0.0) -> float:
    """
    안전하게 문자열을 float로 변환
    
    Args:
        value: 변환할 값 (str, int, float, None 등)
        default: 변환 실패 시 기본값
    
    Returns:
        float 값
    """
    if value is None:
        return default
    
    if isinstance(value, (int, float)):
        return float(value)
    
    if isinstance(value, str):
        # 빈 문자열 체크
        cleaned = value.replace(",", "").strip()
        if not cleaned:
            return default
        try:
            return float(cleaned)
        except (ValueError, TypeError):
            return default
    
    return default


def get_access_token() -> str:
    """KIS API 액세스 토큰"""
    token = settings.kis_access_token
    if not token:
        raise ValueError("KIS_ACCESS_TOKEN이 설정에 없습니다.")
    return token


def get_current_price(asset_code: str) -> float:
    """
    개별 자산 현재가 조회
    
    Args:
        asset_code: 종목코드 (6자리)
    
    Returns:
        현재가 (float), 조회 실패 시 0
    """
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
    
    try:
        res = requests.get(url, headers=headers, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        
        if "output" not in data:
            return 0
        
        price_str = data["output"].get("stck_prpr", "0")
        return float(price_str.replace(",", ""))
    
    except Exception as e:
        print(f"현재가 조회 오류 {asset_code}: {e}")
        return 0


def get_price_dict(asset_code: str) -> Dict:
    """
    현재가 조회 (API 응답 형식)
    
    Returns:
        {"asset_code": str, "price": str}
    """
    price = get_current_price(asset_code)
    return {
        "asset_code": asset_code,
        "price": str(int(price))
    }


def get_index_price(index_code: str) -> Optional[Dict]:
    """
    지수 현재가 조회 (코스피, 코스닥 등) - 참고 코드 기준
    
    Args:
        index_code: 지수 코드
            - "0001": 코스피
            - "1001": 코스닥
    
    Returns:
        {
            "index_code": str,
            "index_name": str,
            "price": float,
            "change": float,
            "change_rate": float,
            "volume": int
        } or None
    """
    access_token = get_access_token()
    base_url = settings.kis_base_url
    if not base_url:
        print(f"[지수현재가] base_url이 설정되지 않음: index_code={index_code}")
        return None
    
    # 지수 기간별 시세 조회 API (참고 코드 기준)
    # GET /uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice
    # TR ID: FHKUP03500100
    url = f"{base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {access_token}",
        "appkey": settings.kis_app_key or "",
        "appsecret": settings.kis_app_secret or "",
        "tr_id": "FHKUP03500100",
        "custtype": "P",  # P: 개인
    }
    
    # 오늘 날짜만 조회 (참고 코드 기준)
    today = datetime.now().strftime("%Y%m%d")
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "U",  # U: 업종
        "FID_INPUT_ISCD": index_code,   # 0001: 코스피, 1001: 코스닥
        "FID_INPUT_DATE_1": today,      # 시작일(당일)
        "FID_INPUT_DATE_2": today,       # 종료일(당일)
        "FID_PERIOD_DIV_CODE": "D",     # D: 일봉
    }
    
    index_names = {
        "0001": "코스피",
        "1001": "코스닥",
        "101010": "코스피",  # 호환성 유지
        "101030": "코스닥",  # 호환성 유지
    }
    
    try:
        print(f"[지수현재가] API 호출 시작: index_code={index_code}, url={url}")
        print(f"[지수현재가] 파라미터: {params}")
        res = requests.get(url, headers=headers, params=params, timeout=30)
        print(f"[지수현재가] HTTP 상태 코드: {res.status_code}")
        res.raise_for_status()
        data = res.json()
        print(f"[지수현재가] API 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
        
        if data.get("rt_cd") != "0":
            error_msg = data.get("msg1", "Unknown error")
            print(f"[지수현재가] API 오류 응답: rt_cd={data.get('rt_cd')}, msg1={error_msg}")
            print(f"[지수현재가] 전체 응답: {data}")
            return None
        
        # inquire-daily-indexchartprice API는 output1 필드 사용 (참고 코드 기준)
        if "output1" not in data or not data["output1"]:
            print(f"[지수현재가] output1 필드 없음")
            return None
        
        output1 = data["output1"]
        print(f"[지수현재가] output1 데이터 ({index_code}): {output1}")
        
        # 참고 코드와 정확히 동일한 필드명 사용
        # 참고 코드: current = float(output1.get('bstp_nmix_prpr', 0))
        # 참고 코드: prev = float(output1.get('prdy_nmix', 0))
        # 참고 코드: change_rate = float(output1.get('bstp_nmix_prdy_ctrt', 0))
        price = safe_float(output1.get("bstp_nmix_prpr", "0"))
        prev_price = safe_float(output1.get("prdy_nmix", "0"))
        change_rate = safe_float(output1.get("bstp_nmix_prdy_ctrt", "0"))
        volume = int(safe_float(output1.get("acml_vol", "0")))
        
        print(f"[지수현재가] 파싱 결과 ({index_code}): price={price}, prev_price={prev_price}, change_rate={change_rate}, volume={volume}")
        
        # change 계산 (참고 코드와 동일: change = current - prev)
        change = price - prev_price
        
        result = {
            "index_code": index_code,
            "index_name": index_names.get(index_code, "지수"),
            "price": price,
            "change": change,
            "change_rate": round(change_rate, 2),
            "volume": volume,
        }
        
        print(f"[지수현재가] 반환 데이터 ({index_code}): {result}")
        
        return result
    
    except Exception as e:
        print(f"[지수현재가] 조회 오류 {index_code}: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_index_chart_data(index_code: str, days: int = 90) -> Optional[List[Dict]]:
    """
    지수 차트 데이터 조회 (코스피, 코스닥 등) - 참고 코드 기준
    
    Args:
        index_code: 지수 코드
            - "0001": 코스피
            - "1001": 코스닥
        days: 조회할 일수 (기본 90일 = 3개월)
    
    Returns:
        [{"date": str, "price": float}, ...] or None
    """
    access_token = get_access_token()
    base_url = settings.kis_base_url
    if not base_url:
        return None
    
    # 지수 일봉 조회 API: GET /uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice
    # TR ID: FHKUP03500100
    url = f"{base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {access_token}",
        "appkey": settings.kis_app_key or "",
        "appsecret": settings.kis_app_secret or "",
        "tr_id": "FHKUP03500100",
        "custtype": "P",  # P: 개인
    }
    
    # 날짜 계산 (3개월 전 ~ 오늘)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    # 코드 매핑 (호환성 유지)
    code_mapping = {
        "101010": "0001",  # 코스피
        "101030": "1001",  # 코스닥
    }
    actual_code = code_mapping.get(index_code, index_code)
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "U",  # U: 업종 (참고 코드 기준)
        "FID_INPUT_ISCD": actual_code,   # 0001: 코스피, 1001: 코스닥
        "FID_INPUT_DATE_1": start_date.strftime("%Y%m%d"),
        "FID_INPUT_DATE_2": end_date.strftime("%Y%m%d"),
        "FID_PERIOD_DIV_CODE": "D",     # D: 일봉
    }
    
    try:
        res = requests.get(url, headers=headers, params=params, timeout=30)
        res.raise_for_status()
        data = res.json()
        
        if data.get("rt_cd") != "0":
            error_msg = data.get("msg1", "Unknown error")
            print(f"[지수차트] API 오류 응답: rt_cd={data.get('rt_cd')}, msg1={error_msg}")
            return None
        
        if "output2" not in data or not data["output2"]:
            print(f"[지수차트] output2 필드 없음 또는 비어있음")
            return None
        
        result = []
        for item in data["output2"]:
            # inquire-daily-indexchartprice API 응답 필드명
            date_str = item.get("bstp_nmix_prdy_clpr", item.get("stck_bsop_date", ""))
            price = safe_float(item.get("bstp_nmix_prpr", item.get("bstp_nmix_clpr", "0")))
            
            if date_str and price > 0:
                # YYYYMMDD 형식을 YYYY-MM-DD로 변환
                if len(date_str) == 8:
                    formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                else:
                    formatted_date = date_str
                
                result.append({
                    "date": formatted_date,
                    "price": price,
                })
        
        # 날짜순 정렬
        result.sort(key=lambda x: x["date"])
        
        print(f"[지수차트] 조회 성공: {len(result)}개 데이터 수신")
        return result if result else None
    
    except Exception as e:
        print(f"[지수차트] 조회 오류 {index_code}: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_us_market_index(symbol: str = "SPX", index_name: str = "S&P 500") -> Optional[Dict]:
    """
    미국 증시 지수 조회 (S&P 500, 다우존스, 나스닥) - 환율과 같은 API 사용
    
    Args:
        symbol: 종목 코드 ("SPX", ".DJI", "COMP")
        index_name: 지수 이름 ("S&P 500", "다우존스", "나스닥")
    
    Returns:
        {
            "index_name": str,
            "price": float,
            "change": float,
            "change_rate": float,
        } or None
    """
    access_token = get_access_token()
    base_url = settings.kis_base_url
    if not base_url:
        print(f"[미국증시-{index_name}] base_url이 설정되지 않음")
        return None
    
    # 해외주식 기간별 시세 API (환율과 같은 API 사용)
    # GET /uapi/overseas-price/v1/quotations/inquire-daily-chartprice
    # TR ID: FHKST03030100
    url = f"{base_url}/uapi/overseas-price/v1/quotations/inquire-daily-chartprice"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {access_token}",
        "appkey": settings.kis_app_key or "",
        "appsecret": settings.kis_app_secret or "",
        "tr_id": "FHKST03030100",
    }
    
    # 오늘과 어제 날짜 (주말 고려해서 5일 전부터)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=5)
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "N",  # N: 해외지수
        "FID_INPUT_ISCD": symbol,  # SPX, .DJI, COMP
        "FID_INPUT_DATE_1": start_date.strftime("%Y%m%d"),
        "FID_INPUT_DATE_2": end_date.strftime("%Y%m%d"),
        "FID_PERIOD_DIV_CODE": "D",  # D: 일봉
    }
    
    try:
        print(f"[미국증시-{index_name}] API 호출 시작: url={url}, symbol={symbol}")
        print(f"[미국증시-{index_name}] 파라미터: {params}")
        res = requests.get(url, headers=headers, params=params, timeout=30)
        print(f"[미국증시-{index_name}] HTTP 상태 코드: {res.status_code}")
        
        # 500 에러 등 HTTP 에러 처리
        if res.status_code != 200:
            print(f"[미국증시-{index_name}] HTTP {res.status_code} 에러: {res.text[:200]}")
            return None
        
        data = res.json()
        print(f"[미국증시-{index_name}] API 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
        
        # 디버깅: API 응답 확인
        if data.get("rt_cd") != "0":
            print(f"[미국증시-{index_name}] API 오류 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
            print(f"[미국증시-{index_name}] 전체 응답: {data}")
            return None
        
        # output1: 현재 지수 정보 (환율과 같은 구조)
        if "output1" not in data:
            print(f"[미국증시-{index_name}] output1 필드 없음. 응답: {data}")
            return None
        
        output1 = data["output1"]
        print(f"[미국증시-{index_name}] output1 데이터: {output1}")
        
        # 응답 필드명 (환율과 동일한 구조)
        # ovrs_nmix_prpr: 현재가
        # ovrs_nmix_prdy_clpr: 전일 종가
        # ovrs_nmix_prdy_vrss: 전일 대비
        # prdy_ctrt: 전일 대비율
        price = safe_float(output1.get("ovrs_nmix_prpr", "0"))
        prev_price = safe_float(output1.get("ovrs_nmix_prdy_clpr", "0"))
        change = safe_float(output1.get("ovrs_nmix_prdy_vrss", "0"))
        change_rate = safe_float(output1.get("prdy_ctrt", "0"))
        
        # change와 change_rate가 없으면 계산
        if change == 0 and price > 0 and prev_price > 0:
            change = price - prev_price
        if change_rate == 0 and prev_price > 0:
            change_rate = (change / prev_price * 100) if prev_price > 0 else 0
        
        print(f"[미국증시-{index_name}] 파싱 결과: price={price}, prev_price={prev_price}, change={change}, change_rate={change_rate}")
        
        return {
            "index_name": index_name,
            "price": price,
            "change": change,
            "change_rate": round(change_rate, 2),
        }
    
    except Exception as e:
        print(f"미국증시 조회 오류 ({index_name}): {e}")
        import traceback
        traceback.print_exc()
        return None


def get_dollar_index() -> Optional[Dict]:
    """
    달러 인덱스 조회 (DXZ25) - 참고 코드 기준
    
    Returns:
        {
            "index_name": str,
            "price": float,
            "change": float,
            "change_rate": float,
        } or None
    """
    access_token = get_access_token()
    base_url = settings.kis_base_url
    if not base_url:
        return None
    
    # 해외선물옵션 현재가 조회 API
    # GET /uapi/overseas-futureoption/v1/quotations/inquire-price
    # TR ID: HHDFC55010000
    url = f"{base_url}/uapi/overseas-futureoption/v1/quotations/inquire-price"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {access_token}",
        "appkey": settings.kis_app_key or "",
        "appsecret": settings.kis_app_secret or "",
        "tr_id": "HHDFC55010000",
        "custtype": "P",
    }
    
    # 종목코드: DXZ25 (2025년 12월물)
    params = {
        "SRS_CD": "DXZ25",
    }
    
    try:
        print(f"[달러인덱스] API 호출 시작: url={url}")
        print(f"[달러인덱스] 파라미터: {params}")
        res = requests.get(url, headers=headers, params=params, timeout=30)
        print(f"[달러인덱스] HTTP 상태 코드: {res.status_code}")
        
        if res.status_code != 200:
            print(f"[달러인덱스] HTTP {res.status_code} 에러: {res.text[:200]}")
            return None
        
        data = res.json()
        print(f"[달러인덱스] API 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
        
        if data.get("rt_cd") != "0":
            print(f"[달러인덱스] API 오류 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
            print(f"[달러인덱스] 전체 응답: {data}")
            return None
        
        # output1: 현재가 정보 (참고 코드 기준)
        if "output1" not in data:
            print(f"[달러인덱스] output1 필드 없음. 응답: {data}")
            return None
        
        output1 = data["output1"]
        print(f"[달러인덱스] output1 데이터: {output1}")
        print(f"[달러인덱스] output1 전체 키: {list(output1.keys())}")
        
        # 응답 필드명 (실제 응답 기준)
        # last_price: 현재가 (공백 포함 가능: "         98.995")
        # prev_diff_price: 전일 대비 가격변동 (공백 포함 가능: "          0.025")
        # prev_diff_rate: 전일 대비율 (공백 포함 가능: "     -0.03")
        # prev_price: 전일 종가
        # prev_diff_flag: 전일 대비 부호 ("5": 하락, "1" 또는 "2": 상승)
        price_str = output1.get("last_price", "0")
        change_str = output1.get("prev_diff_price", "0")
        change_rate_str = output1.get("prev_diff_rate", "0")
        prev_price_str = output1.get("prev_price", "0")
        prev_diff_flag = output1.get("prev_diff_flag", "")
        
        print(f"[달러인덱스] 원본 문자열: price='{price_str}', change='{change_str}', change_rate='{change_rate_str}', prev_price='{prev_price_str}', flag='{prev_diff_flag}'")
        
        # safe_float는 공백을 자동으로 제거
        price = safe_float(price_str)
        change_abs = abs(safe_float(change_str))  # 절댓값 (prev_diff_price는 항상 양수로 나올 수 있음)
        change_rate_raw = safe_float(change_rate_str)  # 원본 값 (부호 포함: "-0.03")
        prev_price = safe_float(prev_price_str)
        
        # prev_diff_rate의 부호를 우선 사용 (이미 부호가 포함되어 있음)
        # prev_diff_flag도 확인하여 일관성 체크
        if change_rate_raw < 0:
            # 하락: change_rate가 음수이면 change도 음수
            change = -change_abs
            change_rate = change_rate_raw  # 이미 음수
        elif change_rate_raw > 0:
            # 상승: change_rate가 양수이면 change도 양수
            change = change_abs
            change_rate = change_rate_raw  # 이미 양수
        else:
            # change_rate가 0이면 prev_diff_flag로 판단
            if prev_diff_flag in ["4", "5"]:
                # 하락
                change = -change_abs
                change_rate = -(change_abs / prev_price * 100) if prev_price > 0 else 0
            elif prev_diff_flag in ["1", "2"]:
                # 상승
                change = change_abs
                change_rate = (change_abs / prev_price * 100) if prev_price > 0 else 0
            else:
                # 둘 다 없으면 계산
                if prev_price > 0:
                    calculated_change = price - prev_price
                    change = calculated_change
                    change_rate = (calculated_change / prev_price * 100) if prev_price > 0 else 0
                else:
                    change = 0
                    change_rate = 0
        
        print(f"[달러인덱스] 파싱 결과: price={price}, change={change}, change_rate={change_rate}, prev_price={prev_price}, flag={prev_diff_flag}")
        
        return {
            "index_name": "달러 인덱스",
            "price": price,
            "change": change,
            "change_rate": round(change_rate, 2),
        }
    
    except Exception as e:
        print(f"달러인덱스 조회 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_exchange_rate() -> Optional[Dict]:
    """
    원/달러 환율 조회
    
    Returns:
        {
            "currency": str,
            "rate": float,
            "change": float,
            "change_rate": float,
        } or None
    """
    access_token = get_access_token()
    base_url = settings.kis_base_url
    if not base_url:
        return None
    
    # 환율 조회 API (참고 코드 기준)
    # GET /uapi/overseas-price/v1/quotations/inquire-daily-chartprice
    # TR ID: FHKST03030100
    url = f"{base_url}/uapi/overseas-price/v1/quotations/inquire-daily-chartprice"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {access_token}",
        "appkey": settings.kis_app_key or "",
        "appsecret": settings.kis_app_secret or "",
        "tr_id": "FHKST03030100",
    }
    
    # 오늘과 어제 날짜 (주말 고려해서 5일 전부터)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=5)
    
    params = {
        "FID_COND_MRKT_DIV_CODE": "X",  # X: 환율
        "FID_INPUT_ISCD": "FX@KRW",  # 원/달러 환율 코드
        "FID_INPUT_DATE_1": start_date.strftime("%Y%m%d"),
        "FID_INPUT_DATE_2": end_date.strftime("%Y%m%d"),
        "FID_PERIOD_DIV_CODE": "D",  # D: 일봉
    }
    
    try:
        print(f"[환율] API 호출 시작: url={url}")
        print(f"[환율] 파라미터: {params}")
        res = requests.get(url, headers=headers, params=params, timeout=30)
        print(f"[환율] HTTP 상태 코드: {res.status_code}")
        
        # 500 에러 등 HTTP 에러 처리
        if res.status_code != 200:
            print(f"[환율] HTTP {res.status_code} 에러: {res.text[:200]}")
            return None
        
        data = res.json()
        print(f"[환율] API 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
        
        # 디버깅: API 응답 확인
        if data.get("rt_cd") != "0":
            print(f"[환율] API 오류 응답: rt_cd={data.get('rt_cd')}, msg1={data.get('msg1')}")
            print(f"[환율] 전체 응답: {data}")
            return None
        
        # output1: 현재 환율 정보 (참고 코드 기준)
        if "output1" not in data:
            print(f"[환율] output1 필드 없음. 응답: {data}")
            return None
        
        output1 = data["output1"]
        print(f"[환율] output1 데이터: {output1}")
        
        # 응답 필드명 (참고 코드 기준)
        # ovrs_nmix_prpr: 현재가
        # ovrs_nmix_prdy_clpr: 전일 종가
        # ovrs_nmix_prdy_vrss: 전일 대비
        # prdy_ctrt: 전일 대비율
        rate = safe_float(output1.get("ovrs_nmix_prpr", "0"))
        prev_rate = safe_float(output1.get("ovrs_nmix_prdy_clpr", "0"))
        change = safe_float(output1.get("ovrs_nmix_prdy_vrss", "0"))
        change_rate = safe_float(output1.get("prdy_ctrt", "0"))
        
        # change와 change_rate가 없으면 계산
        if change == 0 and rate > 0 and prev_rate > 0:
            change = rate - prev_rate
        if change_rate == 0 and prev_rate > 0:
            change_rate = (change / prev_rate * 100) if prev_rate > 0 else 0
        
        print(f"[환율] 파싱 결과: rate={rate}, prev_rate={prev_rate}, change={change}, change_rate={change_rate}")
        
        return {
            "currency": "USD/KRW",
            "rate": rate,
            "change": change,
            "change_rate": round(change_rate, 2),
        }
    
    except Exception as e:
        print(f"[환율] 조회 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


# 캐싱을 위한 전역 변수
_market_overview_cache = None
_market_overview_cache_time = None
CACHE_DURATION = 60  # 60초 캐시

def get_historical_data(
    market_type: str,  # "N" (해외지수), "X" (환율)
    symbol: str,  # "SPX" (S&P 500), "FX@KRW" (환율)
    period: str = "M"  # "D" (일), "W" (주), "M" (월), "Y" (년)
) -> Optional[List[Dict]]:
    """
    해외주식 기간별 시세 조회 (해외지수, 환율)
    
    Args:
        market_type: "N" (해외지수), "X" (환율)
        symbol: 종목코드 ("SPX", "FX@KRW" 등)
        period: "D" (일), "W" (주), "M" (월), "Y" (년)
    
    Returns:
        [{"date": str, "price": float}, ...] or None
    """
    access_token = get_access_token()
    base_url = settings.kis_base_url
    if not base_url:
        return None
    
    # 최근 3개월 데이터 조회
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)  # 3개월 전
    
    # GET /uapi/overseas-price/v1/quotations/inquire-daily-chartprice
    # TR ID: FHKST03030100
    url = f"{base_url}/uapi/overseas-price/v1/quotations/inquire-daily-chartprice"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {access_token}",
        "appkey": settings.kis_app_key or "",
        "appsecret": settings.kis_app_secret or "",
        "tr_id": "FHKST03030100",
    }
    
    # S&P 500과 환율 모두 같은 API 사용
    # Query Parameter 형식으로 변경
    if market_type == "N":  # 해외지수 (S&P 500)
        params = {
            "FID_COND_MRKT_DIV_CODE": "N",  # N: 해외지수
            "FID_INPUT_ISCD": symbol,  # SPX
            "FID_INPUT_DATE_1": start_date.strftime("%Y%m%d"),
            "FID_INPUT_DATE_2": end_date.strftime("%Y%m%d"),
            "FID_PERIOD_DIV_CODE": period,  # D: 일, W: 주, M: 월, Y: 년
        }
    else:  # 환율
        params = {
            "FID_COND_MRKT_DIV_CODE": "X",  # X: 환율
            "FID_INPUT_ISCD": symbol,  # FX@KRW
            "FID_INPUT_DATE_1": start_date.strftime("%Y%m%d"),
            "FID_INPUT_DATE_2": end_date.strftime("%Y%m%d"),
            "FID_PERIOD_DIV_CODE": period,  # D: 일, W: 주, M: 월, Y: 년
        }
    
    # 재시도 로직 (최대 3회, 지수 백오프)
    max_retries = 3
    retry_delay = 2  # 초기 지연 시간 (초)
    
    for attempt in range(max_retries):
        try:
            print(f"[기간별시세] API 호출 시작 (시도 {attempt + 1}/{max_retries}): market_type={market_type}, symbol={symbol}, period={period}")
            print(f"[기간별시세] 파라미터: {params}")
            
            res = requests.get(url, headers=headers, params=params, timeout=30)
            
            if res.status_code != 200:
                print(f"[기간별시세] HTTP {res.status_code} 에러: {res.text[:200]}")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    print(f"[기간별시세] {wait_time}초 후 재시도...")
                    time.sleep(wait_time)
                    continue
                return None
            
            data = res.json()
            
            # 응답 코드 확인
            if data.get("rt_cd") != "0":
                error_msg = data.get("msg1", "Unknown error")
                print(f"[기간별시세] API 오류 응답: rt_cd={data.get('rt_cd')}, msg1={error_msg}")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    print(f"[기간별시세] {wait_time}초 후 재시도...")
                    time.sleep(wait_time)
                    continue
                return None
            
            # output2 확인
            if "output2" not in data:
                print(f"[기간별시세] output2 필드 없음. 응답 키: {list(data.keys())}")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    print(f"[기간별시세] {wait_time}초 후 재시도...")
                    time.sleep(wait_time)
                    continue
                return None
            
            if not data["output2"]:
                print(f"[기간별시세] output2가 비어있음")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    print(f"[기간별시세] {wait_time}초 후 재시도...")
                    time.sleep(wait_time)
                    continue
                return None
            
            # output2에서 일자별 데이터 추출
            result = []
            for item in data["output2"]:
                # inquire-daily-chartprice API 응답 필드명 (문서 기준)
                date_str = item.get("stck_bsop_date", "")  # 영업 일자
                price = safe_float(item.get("ovrs_nmix_prpr", "0"))  # 현재가
                
                if date_str and price > 0:
                    # YYYYMMDD 형식을 YYYY-MM-DD로 변환
                    if len(date_str) == 8:
                        formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                    else:
                        formatted_date = date_str
                    
                    result.append({
                        "date": formatted_date,
                        "price": price,
                    })
            
            # 날짜순 정렬
            result.sort(key=lambda x: x["date"])
            
            print(f"[기간별시세] 조회 성공: {len(result)}개 데이터 수신")
            if result:
                print(f"[기간별시세] 첫 데이터: {result[0]}, 마지막 데이터: {result[-1]}")
            
            return result if result else None
        
        except (requests.exceptions.ConnectTimeout, requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            if attempt < max_retries - 1:
                wait_time = retry_delay * (2 ** attempt)  # 지수 백오프: 2초, 4초, 8초
                print(f"[기간별시세] 연결 타임아웃/에러 발생 (시도 {attempt + 1}/{max_retries}): {e}")
                print(f"[기간별시세] {wait_time}초 후 재시도...")
                time.sleep(wait_time)
                continue
            else:
                print(f"[기간별시세] 최대 재시도 횟수 초과. 조회 실패: {e}")
                import traceback
                traceback.print_exc()
                return None
        
        except Exception as e:
            print(f"[기간별시세] 조회 오류: {e}")
            import traceback
            traceback.print_exc()
            return None


def get_market_overview() -> Dict:
    """
    시장 개요 데이터 조회 (코스피, 코스닥, 미국증시, 환율)
    API 호출 제한을 피하기 위해 캐싱 적용
    
    Returns:
        {
            "kospi": Dict,
            "kosdaq": Dict,
            "us_market": Dict,
            "exchange_rate": Dict,
        }
    """
    global _market_overview_cache, _market_overview_cache_time
    
    # 캐시 확인
    from datetime import datetime
    now = datetime.now()
    if (_market_overview_cache is not None and 
        _market_overview_cache_time is not None and
        (now - _market_overview_cache_time).total_seconds() < CACHE_DURATION):
        print("[시장개요] 캐시된 데이터 사용")
        return _market_overview_cache
    
    # 캐시 미스 또는 만료 - 새로 조회
    print("[시장개요] 새 데이터 조회 중...")
    
    # API 호출 제한을 피하기 위해 순차적으로 호출
    import time
    
    result = {}
    
    # 코스피
    try:
        print("[시장개요] 코스피 조회 시작...")
        kospi_result = get_index_price("0001")  # 참고 코드 기준: 0001
        print(f"[시장개요] 코스피 조회 결과: {kospi_result}")
        result["kospi"] = kospi_result
        time.sleep(0.2)  # 호출 간격
    except Exception as e:
        print(f"[시장개요] 코스피 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["kospi"] = None
    
    # 코스닥
    try:
        print("[시장개요] 코스닥 조회 시작...")
        kosdaq_result = get_index_price("1001")  # 참고 코드 기준: 1001
        print(f"[시장개요] 코스닥 조회 결과: {kosdaq_result}")
        result["kosdaq"] = kosdaq_result
        time.sleep(0.2)
    except Exception as e:
        print(f"[시장개요] 코스닥 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["kosdaq"] = None
    
    # 미국증시 - S&P 500
    try:
        print("[시장개요] S&P 500 조회 시작...")
        sp500_result = get_us_market_index("SPX", "S&P 500")
        print(f"[시장개요] S&P 500 조회 결과: {sp500_result}")
        result["us_market"] = sp500_result
        time.sleep(0.2)
    except Exception as e:
        print(f"[시장개요] S&P 500 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["us_market"] = None
    
    # 다우존스 산업지수
    try:
        print("[시장개요] 다우존스 조회 시작...")
        dow_result = get_us_market_index(".DJI", "다우존스")
        print(f"[시장개요] 다우존스 조회 결과: {dow_result}")
        result["dow_jones"] = dow_result
        time.sleep(0.2)
    except Exception as e:
        print(f"[시장개요] 다우존스 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["dow_jones"] = None
    
    # 나스닥 종합
    try:
        print("[시장개요] 나스닥 조회 시작...")
        nasdaq_result = get_us_market_index("COMP", "나스닥")
        print(f"[시장개요] 나스닥 조회 결과: {nasdaq_result}")
        result["nasdaq"] = nasdaq_result
        time.sleep(0.2)
    except Exception as e:
        print(f"[시장개요] 나스닥 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["nasdaq"] = None
    
    # 환율
    try:
        print("[시장개요] 환율 조회 시작...")
        exchange_result = get_exchange_rate()
        print(f"[시장개요] 환율 조회 결과: {exchange_result}")
        result["exchange_rate"] = exchange_result
        time.sleep(0.2)
    except Exception as e:
        print(f"[시장개요] 환율 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["exchange_rate"] = None
    
    # 달러 인덱스
    try:
        print("[시장개요] 달러 인덱스 조회 시작...")
        dollar_index_result = get_dollar_index()
        print(f"[시장개요] 달러 인덱스 조회 결과: {dollar_index_result}")
        result["dollar_index"] = dollar_index_result
        time.sleep(0.2)
    except Exception as e:
        print(f"[시장개요] 달러 인덱스 조회 실패: {e}")
        import traceback
        traceback.print_exc()
        result["dollar_index"] = None
    
    # 캐시 저장
    _market_overview_cache = result
    _market_overview_cache_time = now
    
    return result


# 날씨 캐싱을 위한 전역 변수
_weather_cache = None
_weather_cache_time = None
WEATHER_CACHE_DURATION = 600  # 10분 캐시


def get_weather(city: str = "Seoul") -> Dict:
    """
    날씨 정보 조회 (OpenWeatherMap API)
    
    Args:
        city: 도시 이름 (기본값: "Seoul")
    
    Returns:
        {
            "city": str,
            "temperature": float,  # 섭씨 온도
            "description": str,     # 날씨 설명 (예: "맑음", "흐림")
            "icon": str,            # 아이콘 코드
            "humidity": int,        # 습도 (%)
            "wind_speed": float,    # 풍속 (m/s)
        }
    """
    global _weather_cache, _weather_cache_time
    
    # API 키 확인
    api_key = settings.weather_api_key
    print(f"[날씨] API 키 확인: {'설정됨' if api_key else '설정되지 않음'}")
    if not api_key:
        print("[날씨] WEATHER_API_KEY가 설정되지 않았습니다.")
        return None
    
    # 캐시 확인
    from datetime import datetime
    now = datetime.now()
    if (_weather_cache is not None and 
        _weather_cache_time is not None and
        (now - _weather_cache_time).total_seconds() < WEATHER_CACHE_DURATION):
        print("[날씨] 캐시된 데이터 사용")
        return _weather_cache
    
    try:
        # OpenWeatherMap API 호출
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "q": city,
            "appid": api_key,
            "units": "metric",  # 섭씨 온도
            "lang": "kr",       # 한국어
        }
        
        print(f"[날씨] API 호출 중... (도시: {city})")
        response = requests.get(url, params=params, timeout=10)
        print(f"[날씨] API 응답 상태 코드: {response.status_code}")
        
        if response.status_code != 200:
            error_data = response.json() if response.text else {}
            error_message = error_data.get("message", response.text)
            print(f"[날씨] API 오류 응답: {error_message}")
            if response.status_code == 401:
                print("[날씨] ⚠️ API 키가 유효하지 않습니다. OpenWeatherMap에서 올바른 API 키를 발급받아주세요.")
            return None
            
        response.raise_for_status()
        data = response.json()
        print(f"[날씨] API 응답 성공: {data.get('name', 'Unknown')}")
        
        # 날씨 설명 한국어 변환
        weather_descriptions = {
            "clear sky": "맑음",
            "few clouds": "구름 조금",
            "scattered clouds": "구름 많음",
            "broken clouds": "흐림",
            "shower rain": "소나기",
            "rain": "비",
            "thunderstorm": "천둥번개",
            "snow": "눈",
            "mist": "안개",
        }
        
        description = data["weather"][0]["description"]
        description_ko = weather_descriptions.get(description, description)
        
        result = {
            "city": data["name"],
            "temperature": round(data["main"]["temp"], 1),
            "description": description_ko,
            "icon": data["weather"][0]["icon"],
            "humidity": data["main"]["humidity"],
            "wind_speed": round(data["wind"]["speed"], 1),
        }
        
        # 캐시 저장
        _weather_cache = result
        _weather_cache_time = now
        
        return result
    
    except Exception as e:
        print(f"[날씨] 조회 오류: {e}")
        import traceback
        traceback.print_exc()
        return None

