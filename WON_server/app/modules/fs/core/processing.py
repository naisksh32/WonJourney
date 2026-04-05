import pandas as pd
# import yfinance as yf
import re
from typing import List, Dict, Any, Optional
from . import utils
from .. import schema as fs_schemas
from datetime import datetime

# --- Gold Standard Unified Calculator (수정됨) ---

def calculate_quarterly_discrete_values(combined_data: Dict[str, Any]) -> Dict[str, Dict[str, Optional[int]]]:
    """
    [수정 사항]
    1. Q3 데이터가 누락된 상태에서 ANNUAL 데이터를 처리할 때, '연간 - 반기 = 하반기(6개월)'로 
       잘못 계산되는 버그를 방지하기 위해 '직전 분기 체크' 로직을 추가했습니다.
    2. IS(손익)와 CF(현금)의 누적 데이터 처리 방식을 명확히 분리했습니다.
    """
    
    # 누적값을 사용하여 분기값을 발라낼 계정들
    CUMULATIVE_ACCOUNTS = {
        **utils.ACCOUNT_BASKET, # IS 계정들
        'ocf': ['영업활동으로 인한 현금흐름', '영업활동현금흐름', '영업활동 현금흐름'], # CF 계정들
        'icf': ['투자활동으로 인한 현금흐름', '투자활동현금흐름', '투자활동 현금흐름'],
        'ffcf': ['재무활동으로 인한 현금흐름', '재무활동현금흐름', '재무활동 현금흐름'],
    }
    
    # IS 계정 중 합산이 필요한 항목 (매출원가, 판관비)
    SUMMABLE_IS_ACCOUNTS = {'cogs', 'sga'}
    # CF 계정 집합 (로직 분기용)
    CF_ACCOUNTS = {'ocf', 'icf', 'ffcf'}

    quarterly_discrete_data: Dict[str, Dict[str, Optional[int]]] = {}
    
    # 연도별 누적값 저장소
    last_cumulative_values: Dict[str, Dict[str, int]] = {}
    # 연도별 처리된 마지막 분기 추적 (Q3 누락 방지용)
    last_processed_quarter: Dict[str, str] = {}

    sorted_labels = sorted(combined_data.keys(), key=lambda x: (
        int(x.split('.')[0]),
        int(x.split('.')[1].replace('Q', '0').replace('ANNUAL', '4'))
    ))

    for label in sorted_labels:
        data = combined_data.get(label)
        year, period_type = label.split('.') # e.g., "2023", "Q3"
        
        # 출력용 라벨 (ANNUAL -> Q4)
        output_label = label.replace('ANNUAL', 'Q4')
        quarterly_discrete_data[output_label] = {}

        # 연도가 바뀌면 누적값 리셋
        if year not in last_cumulative_values:
            last_cumulative_values[year] = {key: 0 for key in CUMULATIVE_ACCOUNTS}
            last_processed_quarter[year] = None

        # 데이터 상태가 정상이 아니면 Skip
        if not data or data.get('status') != '000':
            for acc_key in CUMULATIVE_ACCOUNTS:
                quarterly_discrete_data[output_label][acc_key] = None
            continue

        data_list = data.get('list', [])
        current_period_code = period_type.replace('ANNUAL', 'Q4') # Q1, Q2, Q3, Q4
        
        # ⭐️ [핵심 수정] Q4(ANNUAL) 처리 시, 직전 처리가 Q3였는지 확인
        is_missing_q3 = False
        if current_period_code == 'Q4':
            prev_q = last_processed_quarter.get(year)
            # 직전이 Q3가 아니면(Q2이거나 None이면), Q4 분기값 계산 불가 (6개월치가 됨)
            if prev_q != 'Q3' and prev_q != '11014': # 11014는 Q3 코드
                 is_missing_q3 = True

        for acc_key, name_basket in CUMULATIVE_ACCOUNTS.items():
            current_cumulative = 0
            
            # 1. 누적값 가져오기 전략
            if acc_key in CF_ACCOUNTS:
                # CF: thstrm_amount가 곧 누적값임 (DART 특성)
                item = utils.get_cf_account_item(data_list, name_basket)
                val_str = item.get('thstrm_amount') if item else '0'
                current_cumulative = utils.clean_amount(val_str)
            else:
                # IS: thstrm_add_amount(누적) 우선, 없으면 thstrm_amount
                # Q1은 add_amount가 없을 수 있음 -> amount가 곧 누적
                amount_type = 'thstrm_add_amount'
                if acc_key in SUMMABLE_IS_ACCOUNTS:
                    current_cumulative = utils.get_is_accounts_sum(data_list, name_basket, amount_type)
                else:
                    item = utils.get_account_item(data_list, name_basket, 'IS')
                    # 누적값 우선 시도
                    cumulative_amount_str = item.get(amount_type) if item else None
                    # 누적값 없으면 당기값(Q1 등) 사용
                    if not cumulative_amount_str or cumulative_amount_str == '-':
                        cumulative_amount_str = item.get('thstrm_amount') if item else '0'
                    current_cumulative = utils.clean_amount(cumulative_amount_str)

            # 2. 분기값 계산 (이번 누적 - 저번 누적)
            # Q4인데 Q3가 없었다면 계산 포기 (데이터 왜곡 방지)
            if is_missing_q3 and current_period_code == 'Q4':
                discrete_value = None
            else:
                prev_cumulative = last_cumulative_values[year].get(acc_key, 0)
                discrete_value = current_cumulative - prev_cumulative
            
            # 3. 저장 및 업데이트
            quarterly_discrete_data[output_label][acc_key] = discrete_value
            
            # 다음 분기 계산을 위해 현재 누적값 저장
            # 단, Q4 데이터는 다음 해 계산에 영향 안 주므로 업데이트 불필요하지만 로직 단순화 위해 저장
            last_cumulative_values[year][acc_key] = current_cumulative
        
        # 마지막 처리된 분기 업데이트
        last_processed_quarter[year] = current_period_code
            
    return quarterly_discrete_data

# --- 헬퍼 함수 ---
def _format_date(date_str: Optional[str]) -> Optional[str]:
    if not date_str or len(date_str) != 8: return None
    try:
        return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
    except IndexError:
        return None

# --- REFACTORED Processing 함수들 ---

def process_all_statements(
    combined_data: Dict[str, Any], 
    quarterly_discrete_data: Dict[str, Dict[str, Optional[int]]]
) -> List[Dict[str, Any]]:
    # [기존 로직 유지]
    final_statements: List[Dict[str, Any]] = []

    sorted_labels = sorted(combined_data.keys(), key=lambda x: (
        int(x.split('.')[0]), int(x.split('.')[1].replace('Q', '0').replace('ANNUAL', '4'))
    ))

    for label in sorted_labels:
        output_label = label.replace('ANNUAL', 'Q4')
        statement_entry: Dict[str, Any] = {"period": output_label}
        
        discrete_values = quarterly_discrete_data.get(output_label)
        if not discrete_values:
            continue

        statement_entry['sales'] = discrete_values.get('revenue')
        statement_entry['profit'] = discrete_values.get('net_income')

        data_list = combined_data.get(label, {}).get('list', [])
        # BS(재무상태표)는 '시점' 데이터이므로 누적/분기 개념 없이 그대로 가져옴
        for key, name_basket in [('assets', ['자산총계']), ('liabilities', ['부채총계']), ('equity', ['자본총계'])]:
            item = utils.get_bs_account_item(data_list, name_basket)
            statement_entry[key] = utils.clean_amount(item.get('thstrm_amount')) if item else None
            
        if statement_entry.get('profit') is not None and statement_entry.get('equity') is not None and statement_entry['equity'] != 0:
            statement_entry['roe'] = (statement_entry['profit'] / statement_entry['equity']) * 100 * 4
        else:
            statement_entry['roe'] = None
        
        statement_entry['fcf'] = discrete_values.get('fcf') # 나중에 계산됨

        final_statements.append(statement_entry)

    return final_statements

def process_summary_indicators(major_data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # [기존 로직 유지]
    indicators_map: Dict[str, Dict[str, Any]] = {}
    
    for item in major_data_list:
        idx_nm = item.get('idx_nm')
        idx_val = item.get('idx_val')
        
        if idx_nm and idx_val is not None:
            if isinstance(idx_val, str) and '#######' in idx_val:
                value = None
            else:
                try:
                    value = float(idx_val)
                except (ValueError, TypeError):
                    value = None
            
            indicators_map[idx_nm] = {
                "label": idx_nm, "value": value,
                "unit": "%" if idx_nm in ['부채비율', '유동비율', '(연결)현금배당성향(%)'] else "배",
            }

    required_indicators = ['부채비율', '유동비율', 'ROE', 'PER']
    final_list = [indicators_map[label] for label in required_indicators if label in indicators_map and indicators_map[label]["value"] is not None]
        
    return final_list or [{"label": "ROE", "value": 0.0, "unit": "%"}, {"label": "PER", "value": 0.0, "unit": "배"}]

def process_dividend_history(dividend_data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # [기존 로직 유지] 리스트 표출용 (여기서는 값 가공 없이 보여줌)
    processed_dividends = []
    for record in dividend_data_list:
        if record.get('stock_knd') != '보통주': continue
        processed_dividends.append({
            "period": record.get('period'),
            "record_date": _format_date(record.get('record_date')),
            "payment_date": _format_date(record.get('pay_date')),
            "amount": utils.clean_amount(record.get('div_cash'))
        })
    return processed_dividends

def get_latest_reporting_period(combined_data: Dict[str, Any]) -> str:
    if not combined_data: return "데이터 없음"
    sorted_labels = sorted(combined_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    return sorted_labels[-1]

# --- 12종 시각화 로직 ---

def _process_timeseries_data_for_charts(quarterly_discrete_data: Dict[str, Dict[str, Optional[int]]]) -> Dict[str, List[Optional[Any]]]:
    # [수정 없음] 이미 quarterly_discrete_data가 정제되었으므로 그대로 사용
    chart_data: Dict[str, List[Optional[Any]]] = {
        "labels": [], 'revenue': [], 'op_income': [], 'net_income': [], 
        'cogs': [], 'sga': [], 'interest_exp': []
    }
    if not quarterly_discrete_data: return chart_data
    
    sorted_labels = sorted(quarterly_discrete_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q', ''))))
    chart_data["labels"] = sorted_labels

    for label in sorted_labels:
        discrete_values = quarterly_discrete_data.get(label, {})
        for key in chart_data:
            if key != "labels":
                chart_data[key].append(discrete_values.get(key))
                
    return chart_data

def _process_revenue_ratio_data(preprocessed_data: Dict[str, List[Optional[Any]]]) -> Dict[str, List[Optional[float]]]:
    # [기존 로직 유지]
    chart_data: Dict[str, List[Optional[Any]]] = {"labels": [], "cogs_ratio": [], "sga_ratio": [], "op_income_ratio": []}
    if not preprocessed_data or 'labels' not in preprocessed_data: return {}
    for i, label in enumerate(preprocessed_data['labels']):
        revenue = preprocessed_data['revenue'][i]
        cogs_r, sga_r, op_income_r = None, None, None
        if revenue is not None and revenue > 0:
            cogs = preprocessed_data['cogs'][i]
            sga = preprocessed_data['sga'][i]
            op_income = preprocessed_data['op_income'][i]
            if cogs is not None: cogs_r = (cogs / revenue) * 100
            if sga is not None: sga_r = (sga / revenue) * 100
            if op_income is not None: op_income_r = (op_income / revenue) * 100
        chart_data["labels"].append(label)
        chart_data["cogs_ratio"].append(cogs_r)
        chart_data["sga_ratio"].append(sga_r)
        chart_data["op_income_ratio"].append(op_income_r)
    return {k: ([float(v) if v is not None else None for v in vl] if k != "labels" else vl) for k, vl in chart_data.items()}

def _process_icr_data(preprocessed_data: Dict[str, List[Optional[Any]]]) -> Dict[str, List[Optional[float]]]:
    # [기존 로직 유지]
    if not preprocessed_data or 'labels' not in preprocessed_data: return {}
    icr_list: List[Optional[float]] = []
    for i in range(len(preprocessed_data['labels'])):
        op_income = preprocessed_data['op_income'][i]
        interest_exp = preprocessed_data['interest_exp'][i]
        icr = None
        if op_income is not None and interest_exp is not None:
            if interest_exp > 0: icr = op_income / interest_exp
            elif op_income <= 0: icr = 0.0
        icr_list.append(icr)
    return {"labels": preprocessed_data['labels'], "icr_ratio": [float(v) if v is not None else None for v in icr_list]}

def _process_net_income_data(preprocessed_data: Dict[str, List[Optional[Any]]]) -> Dict[str, List[Optional[float]]]:
    # [기존 로직 유지]
    if not preprocessed_data or 'labels' not in preprocessed_data: return {}
    net_income_ratio_list: List[Optional[float]] = []
    for i in range(len(preprocessed_data['labels'])):
        revenue = preprocessed_data['revenue'][i]
        net_income = preprocessed_data['net_income'][i]
        ratio = None
        if net_income is not None and revenue is not None:
            if revenue > 0: ratio = (net_income / revenue) * 100
            elif net_income <= 0: ratio = 0.0
        net_income_ratio_list.append(ratio)
    return {"labels": preprocessed_data['labels'], "net_income": preprocessed_data['net_income'], "net_income_ratio": [float(v) if v is not None else None for v in net_income_ratio_list]}

def _process_growth_data(major_indicators_data: list) -> Dict[str, List[Optional[float]]]:
    # [기존 로직 유지]
    chart_data: Dict[str, Dict[str, Optional[float]]] = {}
    for item in major_indicators_data:
        if item.get('idx_nm') in ['매출액증가율(YoY)', '영업이익증가율(YoY)']:
            period = f"{item['bsns_year']}.{utils.REPORT_CODE_MAP.get(item['reprt_code'], 'ANNUAL')}"
            if period not in chart_data: chart_data[period] = {}
            key = 'yoy_revenue_growth' if item['idx_nm'] == '매출액증가율(YoY)' else 'yoy_op_income_growth'
            try:
                chart_data[period][key] = float(item['idx_val'])
            except (ValueError, TypeError):
                chart_data[period][key] = None
    
    sorted_periods = sorted(chart_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    return {
        "labels": sorted_periods,
        "yoy_revenue_growth": [chart_data[p].get('yoy_revenue_growth') for p in sorted_periods],
        "yoy_op_income_growth": [chart_data[p].get('yoy_op_income_growth') for p in sorted_periods]
    }

def _process_stability_data(major_indicators_data: list) -> Dict[str, List[Optional[float]]]:
    # [기존 로직 유지]
    chart_data: Dict[str, Dict[str, Optional[float]]] = {}
    for item in major_indicators_data:
        if item.get('idx_nm') in ['부채비율', '유동비율']:
            period = f"{item['bsns_year']}.{utils.REPORT_CODE_MAP.get(item['reprt_code'], 'ANNUAL')}"
            if period not in chart_data: chart_data[period] = {}
            key = 'debt_ratio' if item['idx_nm'] == '부채비율' else 'current_ratio'
            try:
                chart_data[period][key] = float(item['idx_val'])
            except (ValueError, TypeError):
                chart_data[period][key] = None

    sorted_periods = sorted(chart_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    return {
        "labels": sorted_periods,
        "debt_ratio": [chart_data[p].get('debt_ratio') for p in sorted_periods],
        "current_ratio": [chart_data[p].get('current_ratio') for p in sorted_periods]
    }

def _process_cash_flow_ttm(combined_data: dict, quarterly_discrete_data: Dict[str, Dict[str, Optional[int]]]) -> Dict[str, List[Optional[int]]]:
    # [기존 로직 + 안전장치] quarterly_discrete_data를 활용해 TTM 계산
    capex_basket_t, capex_basket_i = ['유형자산의 취득'], ['무형자산의 취득']
    
    # 1. 분기별 CAPEX/FCF 보강
    temp_quarterly_data = {label: data.copy() for label, data in quarterly_discrete_data.items()}
    sorted_labels = sorted(combined_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','0').replace('ANNUAL','4'))))

    # 연도별 누적 CAPEX 추적용
    last_cumulative_capex = {} # {year: amount}

    for label in sorted_labels:
        output_label = label.replace('ANNUAL', 'Q4')
        if output_label not in temp_quarterly_data: continue
        
        year = label.split('.')[0]
        if year not in last_cumulative_capex: last_cumulative_capex[year] = 0

        data_list = combined_data.get(label, {}).get('list', [])
        
        # CAPEX는 CF 항목이므로 '누적' 데이터임. -> 분기로 발라내야 함
        capex_t_item = utils.get_cf_account_item(data_list, capex_basket_t)
        capex_i_item = utils.get_cf_account_item(data_list, capex_basket_i)
        
        raw_capex_t = utils.clean_amount(capex_t_item.get('thstrm_amount')) if capex_t_item else 0
        raw_capex_i = utils.clean_amount(capex_i_item.get('thstrm_amount')) if capex_i_item else 0
        current_cumulative_capex = raw_capex_t + raw_capex_i
        
        # 분기 CAPEX 계산
        discrete_capex = current_cumulative_capex - last_cumulative_capex[year]
        last_cumulative_capex[year] = current_cumulative_capex
        
        temp_quarterly_data[output_label]['capex'] = discrete_capex
        
        ocf = temp_quarterly_data[output_label].get('ocf')
        if ocf is not None:
             temp_quarterly_data[output_label]['fcf'] = ocf - discrete_capex
        else:
             temp_quarterly_data[output_label]['fcf'] = None

    # 2. TTM (4분기 합산) 계산
    ttm_chart_data: Dict[str, List[Optional[int]]] = { "labels": [], "fcf": [], "ocf": [], "icf": [], "ffcf": [], "capex": [] }
    final_sorted_labels = sorted(temp_quarterly_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q',''))))

    if len(final_sorted_labels) < 4: return ttm_chart_data

    for i in range(3, len(final_sorted_labels)):
        current_label = final_sorted_labels[i]
        
        # 4개 분기 중 하나라도 None이면 TTM도 None 처리 (데이터 왜곡 방지)
        range_indices = range(i-3, i+1)
        
        ttm_chart_data["labels"].append(current_label)
        
        for key in ["fcf", "ocf", "icf", "ffcf", "capex"]:
            values = [temp_quarterly_data.get(final_sorted_labels[j], {}).get(key) for j in range_indices]
            
            if any(v is None for v in values):
                ttm_chart_data[key].append(None)
            else:
                ttm_chart_data[key].append(sum(values))
            
    return {key: ([int(v) if v is not None else None for v in value_list] if key != "labels" else value_list) for key, value_list in ttm_chart_data.items()}

def _process_asset_composition(combined_data: dict) -> Dict[str, List[Optional[int]]]:
    # [기존 로직 유지] BS는 분기 계산 필요 없음 (스냅샷)
    BS_ACCOUNT_BASKET = {'total_assets': ['자산총계'], 'current_assets': ['유동자산'], 'non_current_assets': ['비유동자산']}
    chart_data: Dict[str, List[Optional[int]]] = {"labels": [], "total_assets": [], "current_assets": [], "non_current_assets": []}
    if not combined_data: return chart_data
    sorted_labels = sorted(combined_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    for label in sorted_labels:
        data = combined_data.get(label)
        output_label = label.replace('ANNUAL', 'Q4')
        chart_data["labels"].append(output_label)
        if not data or data.get('status') != '000':
            for key in ["total_assets", "current_assets", "non_current_assets"]: chart_data[key].append(None)
            continue
        data_list = data.get('list', [])
        for bs_key, name_basket in BS_ACCOUNT_BASKET.items():
            item = utils.get_bs_account_item(data_list, name_basket)
            chart_data[bs_key].append(utils.clean_amount(item.get('thstrm_amount')) if item else 0)
    return {k: ([int(v) if v is not None else None for v in vl] if k != "labels" else vl) for k, vl in chart_data.items()}

# def _process_dividend_summary_data(dividend_data_list: List[Dict[str, Any]]) -> Dict[str, List[Optional[float]]]:
#     """
#     [최종 수정 버전]
#     1. EPS/DPS 이름 바스켓(List) 적용: 삼성전자의 '기본주당이익' 등 다양한 표기법을 모두 찾아냅니다.
#     2. 배당성향 직접 계산: 보고서 텍스트에 의존하지 않고 (DPS / EPS)로 직접 계산하여 정확도를 높입니다.
#     3. EPS/DPS 누적 분리 로직: (이번 분기 = 이번 누적 - 저번 누적) 적용.
#     """
#     chart_data: Dict[str, Dict[str, Optional[float]]] = {}
    
#     # 데이터를 연도별/분기별로 먼저 정리
#     sorted_records = sorted(dividend_data_list, key=lambda x: x.get('period', ''))
    
#     # 누적 계산용 변수 (연도가 바뀌면 리셋)
#     last_cumulative = {'eps': 0.0, 'dps': 0.0, 'year': ''}

#     # ⭐️ 핵심: 기업마다 다르게 쓰는 용어들을 모두 잡아내는 '그물망'
#     EPS_LABELS = [
#         "(연결)주당순이익(원)", "주당순이익(원)", "기본주당이익(원)", 
#         "분기주당순이익(원)", "반기주당순이익(원)", "보통주 주당순이익(원)",
#         "기본주당순이익(원)", "보통주주당순이익(원)"
#     ]
#     DPS_LABELS = [
#         "주당 현금배당금(원)", "(연결)주당 현금배당금(원)", 
#         "보통주 주당 현금배당금(원)", "현금배당금(주당)", 
#         "주당현금배당금(원)"
#     ]

#     for record in sorted_records:
#         period = record.get('period')
#         # 데이터가 없거나, 보통주가 아니면 건너뜀 (우선주 제외)
#         if not period or (record.get('stock_knd') and record.get('stock_knd') != '보통주'): 
#             continue 
        
#         year = period.split('.')[0]
#         # 연도가 바뀌면 누적값 변수 초기화
#         if year != last_cumulative['year']:
#             last_cumulative = {'eps': 0.0, 'dps': 0.0, 'year': year}

#         se, thstrm_val = record.get('se'), record.get('thstrm')
        
#         # 값이 없거나 이름표(se)가 없으면 패스
#         if not thstrm_val or thstrm_val == '-' or not se: continue
        
#         # 초기화
#         if period not in chart_data:
#             chart_data[period] = {'eps': 0, 'dps': 0, 'payout_ratio': 0}

#         try:
#             # utils.clean_amount가 int/float 모두 처리하도록 수정되었으므로 안전함
#             val = float(utils.clean_amount(thstrm_val))
            
#             # 1. EPS 찾기
#             if se in EPS_LABELS:
#                 # 분기 EPS = 이번 누적 - 저번 누적
#                 quarterly_eps = val - last_cumulative['eps']
#                 chart_data[period]['eps'] = quarterly_eps
#                 last_cumulative['eps'] = val
                
#             # 2. DPS 찾기
#             elif se in DPS_LABELS:
#                 # 분기 DPS = 이번 누적 - 저번 누적
#                 quarterly_dps = val - last_cumulative['dps']
#                 chart_data[period]['dps'] = quarterly_dps
#                 last_cumulative['dps'] = val
            
#         except (ValueError, TypeError):
#             continue

#     # 3. 배당성향(Payout Ratio) 직접 계산 로직
#     # 보고서에 적힌 '%'는 누락이 많으므로 직접 계산이 가장 정확합니다.
#     for period, data in chart_data.items():
#         eps = data['eps']
#         dps = data['dps']
        
#         # EPS가 양수(흑자)이고 배당금이 있을 때만 비율 계산
#         if eps and eps > 0 and dps is not None:
#             calculated_ratio = (dps / eps) * 100
            
#             # 0% ~ 1000% 사이의 정상적인 범위만 인정 (데이터 오기입 방지)
#             if 0 <= calculated_ratio <= 1000:
#                 data['payout_ratio'] = calculated_ratio
#             else:
#                 data['payout_ratio'] = 0 
#         else:
#             # 적자거나 배당 없으면 0%
#             data['payout_ratio'] = 0 

#     # 차트용 라벨 정렬
#     sorted_periods = sorted(chart_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    
#     return {
#         "labels": sorted_periods,
#         "eps": [chart_data[p].get('eps') for p in sorted_periods],
#         "dps": [chart_data[p].get('dps') for p in sorted_periods],
#         "payout_ratio": [chart_data[p].get('payout_ratio') for p in sorted_periods]
#     }

def _process_equity_composition(combined_data: dict) -> Dict[str, List[Optional[int]]]:
    # [기존 로직 유지]
    BS_EQUITY_BASKET = {'total_equity': ['자본총계', '지배기업의 소유주에게 귀속되는 자본', '지배기업 소유주지분'], 'capital_stock': ['자본금'], 'capital_surplus': ['자본잉여금', '주식발행초과금'], 'retained_earnings': ['이익잉여금', '이익잉여금(결손금)'], 'other_capital': ['기타자본구성요소', '기타자본항목']} 
    chart_data: Dict[str, List[Optional[int]]] = { "labels": [], "total_equity": [], "capital_stock": [], "capital_surplus": [], "retained_earnings": [], "other_capital": []}
    if not combined_data: return chart_data
    sorted_labels = sorted(combined_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    for label in sorted_labels:
        data = combined_data.get(label)
        output_label = label.replace('ANNUAL', 'Q4')
        chart_data["labels"].append(output_label)
        if not data or data.get('status') != '000':
            for key in chart_data:
                if key != "labels": chart_data[key].append(None)
            continue
        data_list = data.get('list', [])
        for bs_key, name_basket in BS_EQUITY_BASKET.items():
            item = utils.get_bs_account_item(data_list, name_basket)
            chart_data[bs_key].append(utils.clean_amount(item.get('thstrm_amount')) if item else 0)
    return {k: ([int(v) if v is not None else None for v in vl] if k != "labels" else vl) for k, vl in chart_data.items()}

def _process_liabilities_composition(combined_data: dict) -> Dict[str, List[Optional[int]]]:
    # [기존 로직 유지]
    BS_LIABILITIES_BASKET = {'total_liabilities': ['부채총계'], 'current_liabilities': ['유동부채'], 'non_current_liabilities': ['비유동부채']}
    chart_data: Dict[str, List[Optional[int]]] = {"labels": [], "total_liabilities": [], "current_liabilities": [], "non_current_liabilities": []}
    if not combined_data: return chart_data
    sorted_labels = sorted(combined_data.keys(), key=lambda x: (int(x.split('.')[0]), int(x.split('.')[1].replace('Q','').replace('ANNUAL','4'))))
    for label in sorted_labels:
        data = combined_data.get(label)
        output_label = label.replace('ANNUAL', 'Q4')
        chart_data["labels"].append(output_label)
        if not data or data.get('status') != '000':
            for key in chart_data:
                if key != "labels": chart_data[key].append(None)
            continue
        data_list = data.get('list', [])
        for bs_key, name_basket in BS_LIABILITIES_BASKET.items():
            item = utils.get_bs_account_item(data_list, name_basket)
            chart_data[bs_key].append(utils.clean_amount(item.get('thstrm_amount')) if item else 0)
    return {k: ([int(v) if v is not None else None for v in vl] if k != "labels" else vl) for k, vl in chart_data.items()}

# def _process_market_cap(sector_code: str) -> Dict[str, List[Optional[int]]]:
#     # [기존 로직 유지]
#     try:
#         ticker = yf.Ticker(f"{sector_code}.KS")
#         shares = ticker.fast_info.get("sharesOutstanding") or ticker.info.get("sharesOutstanding", 0)
#         if not shares: return {"labels": [], "market_cap": []}

#         hist = ticker.history(period="10y", interval="1d")
#         if hist.empty: return {"labels": [], "market_cap": []}

#         hist.reset_index(inplace=True)
#         hist['Date'] = pd.to_datetime(hist['Date'])
        
#         quarterly_market_cap_series = hist.groupby(pd.Grouper(key='Date', freq='QE'))['Close'].last() * shares
        
#         return {
#             "labels": quarterly_market_cap_series.index.strftime('%Y.Q%q').tolist(),
#             "market_cap": quarterly_market_cap_series.replace({pd.NA: None}).tolist()
#         }
#     except Exception:
#         return {"labels": [], "market_cap": []}

# --- REFACTORED Master Processing Function ---
def generate_all_visualizations(
    sector_code: str,
    combined_data: dict,
    major_indicators_data: list,
    dividend_data: list,
    quarterly_discrete_data: Dict[str, Dict[str, Optional[int]]]
) -> fs_schemas.Visualizations:
    
    # "단일 진실 공급원"인 quarterly_discrete_data를 직접 사용
    timeseries_data = _process_timeseries_data_for_charts(quarterly_discrete_data)
    
    return fs_schemas.Visualizations(
        quarterly=fs_schemas.QuarterlyData(
            labels=timeseries_data.get("labels", []),
            revenue=timeseries_data.get("revenue", []),
            op_income=timeseries_data.get("op_income", []),
            net_income=timeseries_data.get("net_income", []),
            cogs=timeseries_data.get("cogs", []),
            sga=timeseries_data.get("sga", []),
            interest_exp=timeseries_data.get("interest_exp", []),
        ),
        revenue_ratio=fs_schemas.RevenueRatioData(**_process_revenue_ratio_data(timeseries_data)),
        icr=fs_schemas.IcrData(**_process_icr_data(timeseries_data)),
        net_income=fs_schemas.NetIncomeData(**_process_net_income_data(timeseries_data)),
        growth=fs_schemas.GrowthData(**_process_growth_data(major_indicators_data)),
        stability=fs_schemas.StabilityData(**_process_stability_data(major_indicators_data)),
        # dividend_summary=fs_schemas.DividendSummaryData(**_process_dividend_summary_data(dividend_data)),
        cash_flow_ttm=fs_schemas.CashFlowTTMData(**_process_cash_flow_ttm(combined_data, quarterly_discrete_data)),
        asset_composition=fs_schemas.AssetCompositionData(**_process_asset_composition(combined_data)),
        equity_composition=fs_schemas.EquityCompositionData(**_process_equity_composition(combined_data)),
        liabilities_composition=fs_schemas.LiabilitiesCompositionData(**_process_liabilities_composition(combined_data)),
        # market_cap=fs_schemas.MarketCapData(**_process_market_cap(sector_code))
    )