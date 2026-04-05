# JSON 원본을 읽어 RagDocument 리스트로 변환하는 모듈. 텍스트 생성 템플릿, 메타데이터 정리, 청크 분할 로직 포함.

from __future__ import annotations

import json
import logging
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import get_settings

logger = logging.getLogger(__name__)


def _format_number(value: float | int | None, unit: str = "") -> str:
    """숫자를 읽기 쉬운 형태로 포맷팅 (억 단위)"""
    if value is None:
        return "정보 없음"
    
    if abs(value) >= 1_0000_0000_0000:  # 조 단위
        return f"{value / 1_0000_0000_0000:.2f}조{unit}"
    elif abs(value) >= 1_0000_0000:  # 억 단위
        return f"{value / 1_0000_0000:.0f}억{unit}"
    elif abs(value) >= 1_0000:  # 만 단위
        return f"{value / 1_0000:.0f}만{unit}"
    else:
        return f"{value:,.0f}{unit}"


def _build_company_overview_text(data: Dict[str, Any]) -> str:
    """기업 개요 텍스트 생성"""
    name = data.get("name", "알 수 없음")
    code = data.get("code", "")
    industry = data.get("industry", "")
    latest_period = data.get("latest_period", "")
    
    indicators = data.get("indicators", [])
    indicator_texts = []
    for ind in indicators:
        label = ind.get("label", "")
        value = ind.get("value")
        unit = ind.get("unit", "")
        if value is not None:
            indicator_texts.append(f"{label}: {value:.2f}{unit}")
    
    text = f"""[기업 개요]
회사명: {name}
종목코드: {code}
산업: {industry or '정보 없음'}
최신 기준 기간: {latest_period}

[주요 지표]
{chr(10).join(indicator_texts) if indicator_texts else '정보 없음'}
"""
    return text.strip()


def _get_value_at_index(data_list: list, idx: int) -> Any:
    """리스트에서 인덱스에 해당하는 값을 안전하게 가져옴"""
    if data_list and idx < len(data_list):
        return data_list[idx]
    return None


def _build_statement_text(name: str, statement: Dict[str, Any], viz_data: Dict[str, Any] = None) -> str:
    """분기별 재무제표 텍스트 생성 (모든 재무 데이터 포함)"""
    period = statement.get("period", "")
    
    # 기본 데이터
    sales = statement.get("sales")
    profit = statement.get("profit")
    assets = statement.get("assets")
    liabilities = statement.get("liabilities")
    equity = statement.get("equity")
    roe = statement.get("roe")
    
    # 확장 데이터 초기화
    cogs = op_income = net_income = sga = interest_exp = None
    cogs_ratio = sga_ratio = op_ratio = net_ratio = None
    icr_ratio = None
    yoy_revenue = yoy_op_income = None
    debt_ratio = current_ratio = None
    fcf = ocf = icf = ffcf = capex = None
    total_assets = current_assets = non_current_assets = None
    total_equity = capital_stock = capital_surplus = retained_earnings = other_capital = None
    total_liabilities = current_liabilities = non_current_liabilities = None
    
    if viz_data:
        # quarterly 데이터
        quarterly = viz_data.get("quarterly", {})
        quarterly_labels = quarterly.get("labels", [])
        
        if period in quarterly_labels:
            idx = quarterly_labels.index(period)
            cogs = _get_value_at_index(quarterly.get("cogs", []), idx)
            op_income = _get_value_at_index(quarterly.get("op_income", []), idx)
            net_income = _get_value_at_index(quarterly.get("net_income", []), idx)
            sga = _get_value_at_index(quarterly.get("sga", []), idx)
            interest_exp = _get_value_at_index(quarterly.get("interest_exp", []), idx)
        
        # revenue_ratio 데이터 (비율)
        ratio_data = viz_data.get("revenue_ratio", {})
        ratio_labels = ratio_data.get("labels", [])
        if period in ratio_labels:
            idx = ratio_labels.index(period)
            cogs_ratio = _get_value_at_index(ratio_data.get("cogs_ratio", []), idx)
            sga_ratio = _get_value_at_index(ratio_data.get("sga_ratio", []), idx)
            op_ratio = _get_value_at_index(ratio_data.get("op_income_ratio", []), idx)
        
        # net_income 데이터
        net_income_data = viz_data.get("net_income", {})
        net_labels = net_income_data.get("labels", [])
        if period in net_labels:
            idx = net_labels.index(period)
            net_ratio = _get_value_at_index(net_income_data.get("net_income_ratio", []), idx)
        
        # icr (이자보상배율) 데이터
        icr_data = viz_data.get("icr", {})
        icr_labels = icr_data.get("labels", [])
        if period in icr_labels:
            idx = icr_labels.index(period)
            icr_ratio = _get_value_at_index(icr_data.get("icr_ratio", []), idx)
        
        # growth (성장률) 데이터
        growth_data = viz_data.get("growth", {})
        growth_labels = growth_data.get("labels", [])
        if period in growth_labels:
            idx = growth_labels.index(period)
            yoy_revenue = _get_value_at_index(growth_data.get("yoy_revenue_growth", []), idx)
            yoy_op_income = _get_value_at_index(growth_data.get("yoy_op_income_growth", []), idx)
        
        # stability (안정성) 데이터
        stability_data = viz_data.get("stability", {})
        stability_labels = stability_data.get("labels", [])
        if period in stability_labels:
            idx = stability_labels.index(period)
            debt_ratio = _get_value_at_index(stability_data.get("debt_ratio", []), idx)
            current_ratio = _get_value_at_index(stability_data.get("current_ratio", []), idx)
        
        # cash_flow_ttm (현금흐름) 데이터
        cf_data = viz_data.get("cash_flow_ttm", {})
        cf_labels = cf_data.get("labels", [])
        if period in cf_labels:
            idx = cf_labels.index(period)
            fcf = _get_value_at_index(cf_data.get("fcf", []), idx)
            ocf = _get_value_at_index(cf_data.get("ocf", []), idx)
            icf = _get_value_at_index(cf_data.get("icf", []), idx)
            ffcf = _get_value_at_index(cf_data.get("ffcf", []), idx)
            capex = _get_value_at_index(cf_data.get("capex", []), idx)
        
        # asset_composition (자산구성) 데이터
        asset_data = viz_data.get("asset_composition", {})
        asset_labels = asset_data.get("labels", [])
        if period in asset_labels:
            idx = asset_labels.index(period)
            total_assets = _get_value_at_index(asset_data.get("total_assets", []), idx)
            current_assets = _get_value_at_index(asset_data.get("current_assets", []), idx)
            non_current_assets = _get_value_at_index(asset_data.get("non_current_assets", []), idx)
        
        # equity_composition (자본구성) 데이터
        equity_data = viz_data.get("equity_composition", {})
        equity_labels = equity_data.get("labels", [])
        if period in equity_labels:
            idx = equity_labels.index(period)
            total_equity = _get_value_at_index(equity_data.get("total_equity", []), idx)
            capital_stock = _get_value_at_index(equity_data.get("capital_stock", []), idx)
            capital_surplus = _get_value_at_index(equity_data.get("capital_surplus", []), idx)
            retained_earnings = _get_value_at_index(equity_data.get("retained_earnings", []), idx)
            other_capital = _get_value_at_index(equity_data.get("other_capital", []), idx)
        
        # liabilities_composition (부채구성) 데이터
        liab_data = viz_data.get("liabilities_composition", {})
        liab_labels = liab_data.get("labels", [])
        if period in liab_labels:
            idx = liab_labels.index(period)
            total_liabilities = _get_value_at_index(liab_data.get("total_liabilities", []), idx)
            current_liabilities = _get_value_at_index(liab_data.get("current_liabilities", []), idx)
            non_current_liabilities = _get_value_at_index(liab_data.get("non_current_liabilities", []), idx)
    
    # 텍스트 생성
    text = f"""[{name} {period} 재무제표]

■ 손익계산서
- 매출액: {_format_number(sales, '원')}
- 매출원가: {_format_number(cogs, '원') if cogs else '정보 없음'}
- 판매관리비: {_format_number(sga, '원') if sga else '정보 없음'}
- 영업이익: {_format_number(op_income, '원') if op_income else '정보 없음'}
- 당기순이익: {_format_number(profit or net_income, '원')}
- 이자비용: {_format_number(interest_exp, '원') if interest_exp else '정보 없음'}

■ 수익성 비율
- 매출원가율: {f'{cogs_ratio:.1f}%' if cogs_ratio is not None else '정보 없음'}
- 판매관리비율: {f'{sga_ratio:.1f}%' if sga_ratio is not None else '정보 없음'}
- 영업이익률: {f'{op_ratio:.1f}%' if op_ratio is not None else '정보 없음'}
- 순이익률: {f'{net_ratio:.1f}%' if net_ratio is not None else '정보 없음'}
- 이자보상배율: {f'{icr_ratio:.2f}배' if icr_ratio is not None else '정보 없음'}
- ROE(자기자본이익률): {f'{roe:.2f}%' if roe is not None else '정보 없음'}

■ 성장성 (전년동기대비)
- 매출액증가율: {f'{yoy_revenue:+.1f}%' if yoy_revenue is not None else '정보 없음'}
- 영업이익증가율: {f'{yoy_op_income:+.1f}%' if yoy_op_income is not None else '정보 없음'}

■ 안정성
- 부채비율: {f'{debt_ratio:.1f}%' if debt_ratio is not None else '정보 없음'}
- 유동비율: {f'{current_ratio:.1f}%' if current_ratio is not None else '정보 없음'}

■ 현금흐름 (TTM)
- 잉여현금흐름(FCF): {_format_number(fcf, '원') if fcf is not None else '정보 없음'}
- 영업현금흐름(OCF): {_format_number(ocf, '원') if ocf is not None else '정보 없음'}
- 투자현금흐름(ICF): {_format_number(icf, '원') if icf is not None else '정보 없음'}
- 재무현금흐름(FFCF): {_format_number(ffcf, '원') if ffcf is not None else '정보 없음'}
- 자본적지출(CAPEX): {_format_number(capex, '원') if capex is not None else '정보 없음'}

■ 자산 구성
- 자산총계: {_format_number(total_assets or assets, '원')}
- 유동자산: {_format_number(current_assets, '원') if current_assets else '정보 없음'}
- 비유동자산: {_format_number(non_current_assets, '원') if non_current_assets else '정보 없음'}

■ 자본 구성
- 자본총계: {_format_number(total_equity or equity, '원')}
- 자본금: {_format_number(capital_stock, '원') if capital_stock else '정보 없음'}
- 자본잉여금: {_format_number(capital_surplus, '원') if capital_surplus else '정보 없음'}
- 이익잉여금: {_format_number(retained_earnings, '원') if retained_earnings else '정보 없음'}
- 기타자본항목: {_format_number(other_capital, '원') if other_capital is not None else '정보 없음'}

■ 부채 구성
- 부채총계: {_format_number(total_liabilities or liabilities, '원')}
- 유동부채: {_format_number(current_liabilities, '원') if current_liabilities else '정보 없음'}
- 비유동부채: {_format_number(non_current_liabilities, '원') if non_current_liabilities else '정보 없음'}
"""
    return text.strip()


def _build_trend_analysis_text(name: str, data: Dict[str, Any]) -> str:
    """트렌드 분석 텍스트 생성 (최근 8분기)"""
    statements = data.get("statements", [])
    if not statements:
        return ""
    
    # 최근 8분기 데이터 추출
    recent_statements = statements[-8:] if len(statements) > 8 else statements
    
    text_parts = [f"[{name} 최근 실적 추이]"]
    
    for stmt in recent_statements:
        period = stmt.get("period", "")
        sales = stmt.get("sales")
        profit = stmt.get("profit")
        roe = stmt.get("roe")
        text_parts.append(
            f"- {period}: 매출 {_format_number(sales)}, 순이익 {_format_number(profit)}, ROE {f'{roe:.1f}%' if roe else 'N/A'}"
        )
    
    # 매출 증감 분석
    if len(recent_statements) >= 2:
        prev_sales = recent_statements[-2].get("sales", 0) or 0
        curr_sales = recent_statements[-1].get("sales", 0) or 0
        if prev_sales > 0:
            change = ((curr_sales - prev_sales) / prev_sales) * 100
            text_parts.append(f"\n전분기 대비 매출 변화: {change:+.1f}%")
    
    # YoY 분석 (전년 동기 대비)
    if len(statements) >= 5:
        # 같은 분기 비교
        latest = statements[-1]
        yoy_period = latest.get("period", "")
        
        # 1년 전 동일 분기 찾기
        for stmt in statements[:-4]:
            if stmt.get("period", "").split(".")[0] == str(int(yoy_period.split(".")[0]) - 1):
                quarter = yoy_period.split(".")[-1]
                if stmt.get("period", "").endswith(quarter):
                    prev_yoy_sales = stmt.get("sales", 0) or 0
                    curr_sales = latest.get("sales", 0) or 0
                    if prev_yoy_sales > 0:
                        yoy_change = ((curr_sales - prev_yoy_sales) / prev_yoy_sales) * 100
                        text_parts.append(f"전년 동기 대비 매출 변화: {yoy_change:+.1f}%")
                    break
    
    return "\n".join(text_parts)


def _build_visualization_insights_text(name: str, data: Dict[str, Any]) -> str:
    """시각화 데이터 기반 인사이트 텍스트 생성"""
    viz = data.get("visualizations", {})
    if not viz:
        return ""
    
    text_parts = [f"[{name} 재무 분석 인사이트]"]
    
    # 성장성 분석
    growth = viz.get("growth", {})
    if growth:
        labels = growth.get("labels", [])
        yoy_revenue = growth.get("yoy_revenue_growth", [])
        yoy_op = growth.get("yoy_op_income_growth", [])
        
        if labels and yoy_revenue:
            text_parts.append("\n[성장성]")
            for i, label in enumerate(labels[-4:]):  # 최근 4개
                idx = len(labels) - 4 + i if len(labels) >= 4 else i
                rev_g = yoy_revenue[idx] if idx < len(yoy_revenue) else None
                op_g = yoy_op[idx] if idx < len(yoy_op) else None
                text_parts.append(
                    f"- {label}: 매출 YoY {f'{rev_g:+.1f}%' if rev_g else 'N/A'}, 영업이익 YoY {f'{op_g:+.1f}%' if op_g else 'N/A'}"
                )
    
    # 안정성 분석
    stability = viz.get("stability", {})
    if stability:
        labels = stability.get("labels", [])
        debt_ratio = stability.get("debt_ratio", [])
        current_ratio = stability.get("current_ratio", [])
        
        if labels and debt_ratio:
            text_parts.append("\n[안정성]")
            for i, label in enumerate(labels[-4:]):
                idx = len(labels) - 4 + i if len(labels) >= 4 else i
                debt = debt_ratio[idx] if idx < len(debt_ratio) else None
                curr = current_ratio[idx] if idx < len(current_ratio) else None
                text_parts.append(
                    f"- {label}: 부채비율 {f'{debt:.1f}%' if debt else 'N/A'}, 유동비율 {f'{curr:.1f}%' if curr else 'N/A'}"
                )
    
    # 현금흐름 분석
    cash_flow = viz.get("cash_flow_ttm", {})
    if cash_flow:
        labels = cash_flow.get("labels", [])
        fcf = cash_flow.get("fcf", [])
        ocf = cash_flow.get("ocf", [])
        
        if labels and fcf:
            text_parts.append("\n[현금흐름 (TTM)]")
            for i, label in enumerate(labels[-4:]):
                idx = len(labels) - 4 + i if len(labels) >= 4 else i
                fcf_val = fcf[idx] if idx < len(fcf) else None
                ocf_val = ocf[idx] if idx < len(ocf) else None
                text_parts.append(
                    f"- {label}: 잉여현금흐름 {_format_number(fcf_val)}, 영업현금흐름 {_format_number(ocf_val)}"
                )
    
    return "\n".join(text_parts)


def _generate_doc_id(company_code: str, doc_type: str, period: str = "") -> str:
    """문서 ID 생성"""
    content = f"{company_code}_{doc_type}_{period}"
    return hashlib.md5(content.encode()).hexdigest()[:16]


def _build_company_documents(file_path: Path) -> List[Dict[str, Any]]:
    """
    단일 회사 JSON 파일을 여러 RAG 문서로 변환
    
    Returns:
        List of documents with keys: id, text, metadata
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        logger.warning(f"Failed to load {file_path}: {e}")
        return []
    
    documents = []
    
    name = data.get("name", "알 수 없음")
    code = data.get("code", "")
    dart_no = data.get("dart_no", "")
    industry = data.get("industry", "")
    
    base_metadata = {
        "company_name": name,
        "company_code": code,
        "dart_no": dart_no,
        "industry": industry,
        "source_file": file_path.name,
    }
    
    # 1. 기업 개요 문서
    overview_text = _build_company_overview_text(data)
    if overview_text:
        documents.append({
            "id": _generate_doc_id(code, "overview"),
            "text": overview_text,
            "metadata": {**base_metadata, "doc_type": "overview"},
        })
    
    # 2. 분기별 재무제표 문서 (모든 분기) - 비율 데이터 포함
    statements = data.get("statements", [])
    viz_data = data.get("visualizations", {})
    
    for stmt in statements:  # 모든 분기 인덱싱
        period = stmt.get("period", "")
        stmt_text = _build_statement_text(name, stmt, viz_data)
        if stmt_text:
            documents.append({
                "id": _generate_doc_id(code, "statement", period),
                "text": stmt_text,
                "metadata": {
                    **base_metadata,
                    "doc_type": "statement",
                    "period": period,
                    "year": period.split(".")[0] if "." in period else "",
                    "quarter": period.split(".")[-1] if "." in period else "",
                },
            })
    
    # 3. 트렌드 분석 문서
    trend_text = _build_trend_analysis_text(name, data)
    if trend_text:
        documents.append({
            "id": _generate_doc_id(code, "trend"),
            "text": trend_text,
            "metadata": {**base_metadata, "doc_type": "trend"},
        })
    
    # 4. 시각화 인사이트 문서
    insight_text = _build_visualization_insights_text(name, data)
    if insight_text:
        documents.append({
            "id": _generate_doc_id(code, "insight"),
            "text": insight_text,
            "metadata": {**base_metadata, "doc_type": "insight"},
        })
    
    return documents


def load_documents(
    data_root: Path | str | None = None,
    *,
    limit: int | None = None
) -> List[Dict[str, Any]]:
    """
    지정된 경로의 모든 JSON 파일을 읽어 RAG 문서 리스트로 변환
    
    Args:
        data_root: JSON 파일들이 있는 디렉토리 경로
        limit: 처리할 최대 파일 수 (테스트용)
    
    Returns:
        List of documents with keys: id, text, metadata
    """
    settings = get_settings()
    root = Path(data_root) if data_root else settings.data_root
    
    if not root.exists():
        logger.error(f"Data root does not exist: {root}")
        return []
    
    files = sorted(root.glob("*.json"))
    if limit:
        files = files[:limit]
    
    logger.info(f"Loading documents from {root} ({len(files)} files)")
    
    all_documents = []
    for file_path in files:
        docs = _build_company_documents(file_path)
        all_documents.extend(docs)
        
    logger.info(f"Loaded {len(all_documents)} documents from {len(files)} files")
    
    return all_documents


def get_company_names_mapping(data_root: Path | str | None = None) -> Dict[str, str]:
    """
    회사명 -> 종목코드 매핑 딕셔너리 반환
    다양한 별칭도 포함 (띄어쓰기 제거, 약칭 등)
    """
    settings = get_settings()
    root = Path(data_root) if data_root else settings.data_root
    
    mapping = {}
    
    # 자주 사용되는 약칭 매핑
    common_aliases = {
        "삼성전자": ["삼전", "삼성"],
        "SK하이닉스": ["하이닉스", "SK하닉"],
        "LG전자": ["엘지전자", "LG"],
        "현대자동차": ["현대차", "현차"],
        "기아": ["기아차", "기아자동차"],
        "네이버": ["NAVER"],
        "카카오": ["KAKAO"],
        "삼성SDI": ["삼성에스디아이"],
        "LG화학": ["엘지화학"],
        "포스코홀딩스": ["포스코", "POSCO"],
        "삼성바이오로직스": ["삼바", "삼성바이오"],
        "셀트리온": ["셀트"],
        "현대모비스": ["모비스"],
        "LG에너지솔루션": ["LGES", "엘지에너지"],
        "KB금융": ["KB", "국민은행"],
        "신한지주": ["신한금융", "신한"],
        "하나금융지주": ["하나금융", "하나"],
    }
    
    for file_path in root.glob("*.json"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            name = data.get("name", "")
            code = data.get("code", "")
            if name and code:
                # 기본 이름
                mapping[name] = code
                # 띄어쓰기 제거 버전
                mapping[name.replace(" ", "")] = code
                
                # 약칭 추가
                if name in common_aliases:
                    for alias in common_aliases[name]:
                        mapping[alias] = code
        except Exception:
            continue
    
    logger.info(f"Company mapping created: {len(mapping)} entries")
    return mapping


__all__ = [
    "load_documents",
    "get_company_names_mapping",
]
