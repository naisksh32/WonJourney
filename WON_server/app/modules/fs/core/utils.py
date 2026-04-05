import json
import os
import math
import re
from functools import lru_cache
from typing import Dict, Any, List, Optional, Tuple, Union
from pathlib import Path

# FSRepository는 사용 환경에 맞게 임포트 경로 유지
# from ..repository import FSRepository 

# --- 설정 ---
ACCOUNT_BASKET = {
    'revenue': ['매출액', '수익(매출액)', '영업수익', '매출'],
    'op_income': ['영업이익', '영업이익(손실)'],
    'cogs': ['매출원가', 'ifrs-full_CostOfSales', '매출원가(IFRS)'],
    'sga': ['판매비와관리비', '판매비와 관리비', '판매비', '관리비', '연구개발비', 'ifrs-full_SellingGeneralAndAdministrativeExpenses', '판매비와관리비(IFRS)'],
    'interest_exp': ['이자비용'],  # 금융원가/금융비용은 범위가 너무 넓어서 제외
    'net_income': ['당기순이익', '당기순이익(손실)', '분기순이익', '분기순이익(손실)', '반기순이익', '반기의 순이익', '당기의 순이익', '분기의 순이익']
}

REPORT_CODE_MAP = {
    "11013": "Q1", "11012": "Q2", "11014": "Q3", "11011": "ANNUAL"
}

# --- 헬퍼 함수 ---

def clean_amount(amount_str: Optional[Union[str, int, float]]) -> Union[int, float]:
    """
    [수정] 문자열 금액을 숫자(int or float)로 변환합니다.
    기존에는 무조건 int로 변환하여 소수점(EPS, 배당금 등) 처리 시 에러가 났으나,
    이제는 float 변환도 지원합니다.
    """
    if amount_str is None or amount_str == '' or amount_str == '-': 
        return 0
    
    # 이미 숫자인 경우 바로 반환
    if isinstance(amount_str, (int, float)):
        return amount_str

    try:
        # 쉼표 제거
        cleaned_str = str(amount_str).replace(',', '').strip()
        
        # 1. 정수 변환 시도
        return int(cleaned_str)
    except ValueError:
        try:
            # 2. 실패 시 실수(float) 변환 시도 (EPS, 배당금 등)
            return float(cleaned_str)
        except ValueError:
            # 변환 불가 시 0 반환
            return 0

def get_is_accounts_sum(account_list: List[Dict[str, Any]], name_basket: List[str], amount_type: str = 'thstrm_amount') -> Union[int, float]:
    """
    손익계산서(IS) 계정의 합계를 계산합니다. 
    SGA(판관비)처럼 여러 항목으로 나뉠 수 있는 경우, 관련된 모든 항목을 합산합니다.
    """
    if not account_list: return 0
    total_amount = 0
    
    comprehensive_items = {'판매비와관리비', '판매비와 관리비'}
    sub_items = {'판매비', '관리비'}
    
    # '판매비와 관리비' 통합 항목이 이미 존재하는지 확인 (중복 합산 방지)
    found_comprehensive = any(
        re.sub(r'^[Ⅰ-ⅫIVX\d\(\)\[\]\.\s]*', '', item.get('account_nm', "")).strip() in comprehensive_items
        for item in account_list if item.get('sj_div') in ('IS', 'CIS') and re.sub(r'^[Ⅰ-ⅫIVX\d\(\)\[\]\.\s]*', '', item.get('account_nm', "")).strip() in name_basket
    )

    for item in account_list:
        raw_name = item.get('account_nm', "").strip()
        # 번호/특수문자 제거 정규식
        item_name = re.sub(r'^[Ⅰ-ⅫIVX\d\(\)\[\]\.\s]*', '', raw_name).strip()
        
        if item.get('sj_div') in ('IS', 'CIS') and item_name in name_basket:
            # 통합 항목이 있는데 세부 항목(판매비, 관리비)이 또 나오면 스킵
            if found_comprehensive and item_name in sub_items:
                continue
            
            # 요청된 amount_type(예: thstrm_add_amount) 가져오기
            amount_str = item.get(amount_type)
            
            # 값이 없으면 당기(thstrm_amount) 값으로 대체 시도 (processing.py 로직 지원)
            if not amount_str or amount_str == '-' or amount_str == '0':
                alt_val = item.get('thstrm_amount')
                # 대체 값도 유효할 때만 사용
                if alt_val and alt_val != '-' and alt_val != '0':
                    amount_str = alt_val
                
            total_amount += clean_amount(amount_str)

    return total_amount

def get_account_item(account_list: List[Dict[str, Any]], name_basket: List[str], sj_div: str) -> Optional[Dict[str, Any]]:
    """재무제표 종류(sj_div)에 따라 '단일' 계정 항목을 찾는 범용 헬퍼 함수"""
    if not account_list: return None
    
    target_sj_divs: Tuple[str, ...] = (sj_div,)
    if sj_div == 'IS':
        target_sj_divs = ('IS', 'CIS')

    for item in account_list:
        raw_name = item.get('account_nm', "").strip()
        item_name = re.sub(r'^[Ⅰ-ⅫIVX\d\(\)\[\]\.\s]*', '', raw_name).strip()
        
        if item.get('sj_div') in target_sj_divs and item_name in name_basket:
            return item
    return None

def get_bs_account_item(account_list: List[Dict[str, Any]], name_basket: List[str]) -> Optional[Dict[str, Any]]:
    """get_account_item을 BS(재무상태표)에 특화시켜 호출"""
    return get_account_item(account_list, name_basket, 'BS')

def get_cf_account_item(account_list: List[Dict[str, Any]], name_basket: List[str]) -> Optional[Dict[str, Any]]:
    """get_account_item을 CF(현금흐름표)에 특화시켜 호출"""
    return get_account_item(account_list, name_basket, 'CF')

# --- 데이터 로딩 헬퍼 ---
# (Repository 의존성이 있으므로 기존 로직 유지하되, 타입 힌트만 보강)

def load_combined_financials(fs_repo, dart_no: str) -> Optional[Dict[str, Any]]:
    flat_list = fs_repo.get_combined_financials(dart_no)
    
    if not flat_list or not isinstance(flat_list, list): return None
    
    temp_dict = {}
    for item in flat_list:
        bsns_year, reprt_code = item.get('bsns_year'), item.get('reprt_code')
        if not all([bsns_year, reprt_code]): continue
        
        q_label = REPORT_CODE_MAP.get(reprt_code)
        if not q_label: continue
        
        label = f"{bsns_year}.{q_label}"
        if label not in temp_dict: temp_dict[label] = []
        temp_dict[label].append(item)
        
    return {
        label: {"status": "000", "message": "정상 (pre-processed)", "list": item_list}
        for label, item_list in temp_dict.items()
    }

def load_major_indicators_files(fs_repo, dart_no: str) -> List[Dict[str, Any]]:
    all_indicators_data = fs_repo.get_all_major_indicator_files(dart_no)
    return _add_period_info(all_indicators_data)

def load_dividend_files(fs_repo, dart_no: str) -> List[Dict[str, Any]]:
    all_dividends_data = fs_repo.get_all_dividend_files(dart_no)
    return _add_period_info(all_dividends_data)

def _add_period_info(data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """파일 목록에 연도/분기 정보를 추가하는 내부 헬퍼"""
    processed_list = []
    for record in data_list:
        if 'filename' in record:
            year_match = re.search(r'(\d{4})년', record['filename'])
            report_match = re.search(r'(\d분기|반기|사업)보고서', record['filename'])
            
            if year_match and report_match:
                year, report_type = year_match.group(1), report_match.group(1)
                quarter = ''
                if '1분기' in report_type: quarter = 'Q1'
                elif '반기' in report_type: quarter = 'Q2'
                elif '3분기' in report_type: quarter = 'Q3'
                elif '사업' in report_type: quarter = 'ANNUAL'
                
                if quarter:
                    record['period'] = f"{year}.{quarter}"
        processed_list.append(record)
    return processed_list