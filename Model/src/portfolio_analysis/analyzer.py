# 포트폴리오 분석기
# GPT-OSS-20B를 사용한 투자 포트폴리오 분석

import logging
import re
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from .prompts import BACKTEST_ANALYSIS_PROMPT, AI_RECOMMENDATION_PROMPT

logger = logging.getLogger(__name__)


@dataclass
class Holding:
    """보유 종목"""
    name: str
    weight: float  # 비중 (%)
    return_rate: Optional[float] = None  # 수익률 (%)
    sector: Optional[str] = None  # 섹터
    current_amount: Optional[float] = None  # 현재 평가금액


@dataclass
class BacktestResult:
    """백테스팅 결과"""
    portfolio_return: float  # 포트폴리오 수익률 (%)
    market_return: float  # 시장 수익률 (%)
    portfolio_mdd: float  # 포트폴리오 MDD (%)
    market_mdd: float  # 시장 MDD (%)
    initial_value: float  # 초기 투자금
    final_value: float  # 최종 평가금액
    period_years: int  # 백테스팅 기간 (년)


@dataclass
class AvailableAsset:
    """투자 가능한 자산"""
    asset_code: str
    asset_name: str
    asset_type: str  # ST(주식), EF(ETF), BD(채권), CH(현금)
    sector: Optional[str] = None


@dataclass
class PortfolioData:
    """포트폴리오 데이터"""
    total_value: float  # 총 평가금액
    return_rate: float  # 현재 수익률 (%)
    holdings: List[Holding] = field(default_factory=list)
    backtest: Optional[BacktestResult] = None
    available_assets: Optional[List[AvailableAsset]] = None  # 투자 가능 종목 목록


@dataclass
class AnalysisResult:
    """분석 결과"""
    status: str  # "success" or "error"
    # 백테스팅 분석 결과
    returns_analysis: str = ""  # 수익률 분석
    risk_analysis: str = ""  # 리스크 분석
    overall_evaluation: str = ""  # 종합 평가
    # AI 추천
    portfolio_evaluation: str = ""  # 포트폴리오 종합 평가
    allocation_recommendation: str = ""  # 자산 배분 추천
    action_items: str = ""  # 실행 가능한 제안
    # 에러
    error: Optional[str] = None


def _format_holdings_info(holdings: List[Holding]) -> str:
    """보유 종목 정보를 텍스트로 포맷"""
    if not holdings:
        return "보유 종목 정보 없음"
    
    lines = []
    for h in holdings:
        line = f"- {h.name}: 비중 {h.weight:.1f}%"
        if h.return_rate is not None:
            line += f", 수익률 {h.return_rate:+.1f}%"
        if h.sector:
            line += f" ({h.sector})"
        lines.append(line)
    return "\n".join(lines)


def _format_holdings_detail(holdings: List[Holding], total_value: float) -> str:
    """보유 종목 상세 정보를 텍스트로 포맷"""
    if not holdings:
        return "보유 종목 정보 없음"
    
    lines = []
    for h in holdings:
        amount = h.current_amount or (total_value * h.weight / 100)
        line = f"- {h.name}"
        line += f"\n  · 비중: {h.weight:.1f}%"
        line += f"\n  · 평가금액: {amount:,.0f}원"
        if h.return_rate is not None:
            line += f"\n  · 수익률: {h.return_rate:+.1f}%"
        if h.sector:
            line += f"\n  · 유형: {h.sector}"
        lines.append(line)
    return "\n".join(lines)


def _format_available_assets(assets: List[AvailableAsset]) -> str:
    """투자 가능한 자산 목록을 텍스트로 포맷"""
    if not assets:
        return ""
    
    # 자산 유형별 분류
    stocks = [a for a in assets if a.asset_type == "ST"]
    etfs = [a for a in assets if a.asset_type == "EF"]
    bonds = [a for a in assets if a.asset_type == "BD"]
    
    lines = []
    
    if stocks:
        lines.append("📈 주식:")
        for a in stocks[:15]:  # 최대 15개
            sector_info = f" ({a.sector})" if a.sector else ""
            lines.append(f"  - {a.asset_name}{sector_info}")
        if len(stocks) > 15:
            lines.append(f"  ... 외 {len(stocks) - 15}개")
    
    if etfs:
        lines.append("📊 ETF:")
        for a in etfs[:10]:
            lines.append(f"  - {a.asset_name}")
        if len(etfs) > 10:
            lines.append(f"  ... 외 {len(etfs) - 10}개")
    
    if bonds:
        lines.append("📜 채권:")
        for a in bonds[:10]:
            lines.append(f"  - {a.asset_name}")
        if len(bonds) > 10:
            lines.append(f"  ... 외 {len(bonds) - 10}개")
    
    return "\n".join(lines)


def _parse_section(text: str, section_name: str) -> str:
    """텍스트에서 특정 섹션 추출"""
    pattern = rf"###{section_name}###\s*(.*?)(?=###|$)"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def _clean_llm_output(text: str) -> str:
    """LLM 출력에서 불필요한 태그와 반복 제거"""
    if not text:
        return text
    
    # 1. <reasoning>, <thinking> 등 태그 제거
    text = re.sub(r'<reasoning>.*?</reasoning>', '', text, flags=re.DOTALL)
    text = re.sub(r'<thinking>.*?</thinking>', '', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>.*?</[^>]+>', '', text, flags=re.DOTALL)
    
    # 2. 마크다운 서식 제거
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)  # **bold** -> bold
    text = re.sub(r'\*([^*]+)\*', r'\1', text)      # *italic* -> italic
    text = re.sub(r'`([^`]+)`', r'\1', text)        # `code` -> code
    text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)  # # heading -> heading
    
    # 2. 영어로 된 긴 반복 텍스트 제거 (KODEX 200 ETF 반복 등)
    text = re.sub(r'(Also maybe add [^.]+\.\s*){2,}', '', text)
    text = re.sub(r'(KODEX \d+ ETF[,\s]*){3,}', 'KODEX ETF', text)
    
    # 3. 반복되는 문장 제거
    lines = text.split('\n')
    seen = set()
    unique_lines = []
    
    for line in lines:
        stripped = line.strip()
        # 빈 줄이 아니고 중복이 아닌 경우만 추가
        if stripped and stripped not in seen:
            # 영어로만 된 긴 줄은 스킵 (reasoning 잔여물)
            if len(stripped) > 50 and re.match(r'^[A-Za-z\s\.,\-\?\!\(\)]+$', stripped):
                continue
            seen.add(stripped)
            unique_lines.append(line)
        elif not stripped and unique_lines and unique_lines[-1].strip():
            # 빈 줄은 이전이 빈 줄이 아닐 때만 추가
            unique_lines.append(line)
    
    result = '\n'.join(unique_lines).strip()
    
    # 4. 결과가 너무 짧으면 기본 메시지
    if len(result) < 20:
        return ""
    
    return result


def _remove_repetitions(text: str) -> str:
    """반복되는 문장 제거 (호환성 유지)"""
    return _clean_llm_output(text)


def analyze_backtest(
    portfolio_data: PortfolioData,
    llm_reasoning = None,
) -> Dict[str, str]:
    """
    백테스팅 결과 분석 (수익률 분석, 리스크 분석, 종합 평가)
    
    Returns:
        {
            "returns_analysis": "...",
            "risk_analysis": "...",
            "overall_evaluation": "..."
        }
    """
    if llm_reasoning is None:
        return {
            "returns_analysis": "AI 모델이 로드되지 않았습니다.",
            "risk_analysis": "",
            "overall_evaluation": ""
        }
    
    if not portfolio_data.backtest:
        return {
            "returns_analysis": "백테스팅 데이터가 없습니다.",
            "risk_analysis": "",
            "overall_evaluation": ""
        }
    
    bt = portfolio_data.backtest
    
    # 프롬프트 생성
    prompt = BACKTEST_ANALYSIS_PROMPT.format(
        portfolio_return=f"{bt.portfolio_return:.2f}",
        market_return=f"{bt.market_return:.2f}",
        portfolio_mdd=f"{bt.portfolio_mdd:.2f}",
        market_mdd=f"{bt.market_mdd:.2f}",
        final_value=f"{bt.final_value:,.0f}",
        initial_value=f"{bt.initial_value:,.0f}",
        period=bt.period_years,
        holdings_info=_format_holdings_info(portfolio_data.holdings)
    )
    
    logger.info("📊 백테스팅 분석 시작")
    
    try:
        response = llm_reasoning.invoke(prompt)
        content = response.content if hasattr(response, 'content') else str(response)
        content = _remove_repetitions(content)
        
        # 섹션별로 파싱
        returns = _parse_section(content, "수익률 분석")
        risk = _parse_section(content, "리스크 분석")
        overall = _parse_section(content, "종합 평가")
        
        # 파싱 실패 시 전체 응답 사용
        if not returns and not risk and not overall:
            logger.warning("섹션 파싱 실패, 전체 응답 사용")
            return {
                "returns_analysis": content,
                "risk_analysis": "",
                "overall_evaluation": ""
            }
        
        logger.info("✅ 백테스팅 분석 완료")
        return {
            "returns_analysis": returns,
            "risk_analysis": risk,
            "overall_evaluation": overall
        }
        
    except Exception as e:
        logger.error(f"🚨 백테스팅 분석 실패: {e}")
        return {
            "returns_analysis": f"분석 중 오류 발생: {str(e)}",
            "risk_analysis": "",
            "overall_evaluation": ""
        }


def analyze_recommendation(
    portfolio_data: PortfolioData,
    llm_reasoning = None,
) -> Dict[str, str]:
    """
    AI 추천 분석 (포트폴리오 평가 + 자산 배분 추천)
    
    Returns:
        {
            "portfolio_evaluation": "...",
            "allocation_recommendation": "...",
            "action_items": "..."
        }
    """
    if llm_reasoning is None:
        return {
            "portfolio_evaluation": "AI 모델이 로드되지 않았습니다.",
            "allocation_recommendation": "",
            "action_items": ""
        }
    
    bt = portfolio_data.backtest
    
    # 시장 대비 성과
    if bt:
        diff = bt.portfolio_return - bt.market_return
        if diff > 0:
            vs_market = f"시장 대비 {diff:.2f}%p 초과 수익"
        else:
            vs_market = f"시장 대비 {abs(diff):.2f}%p 미달"
    else:
        vs_market = "데이터 없음"
    
    # 투자 가능 종목 목록
    available_assets_text = ""
    if portfolio_data.available_assets:
        available_assets_text = _format_available_assets(portfolio_data.available_assets)
        available_assets_text = f"\n\n[투자 가능 종목 (아래 목록에서만 추천)]\n{available_assets_text}"
    
    # 프롬프트 생성
    prompt = AI_RECOMMENDATION_PROMPT.format(
        total_value=f"{portfolio_data.total_value:,.0f}",
        return_rate=f"{portfolio_data.return_rate:.2f}",
        vs_market=vs_market,
        holdings_detail=_format_holdings_detail(portfolio_data.holdings, portfolio_data.total_value),
        portfolio_return=f"{bt.portfolio_return:.2f}" if bt else "N/A",
        portfolio_mdd=f"{bt.portfolio_mdd:.2f}" if bt else "N/A",
        available_assets=available_assets_text
    )
    
    logger.info("💡 AI 추천 분석 시작")
    logger.info(f"📝 프롬프트 길이: {len(prompt)}자")
    
    try:
        response = llm_reasoning.invoke(prompt)
        raw_content = response.content if hasattr(response, 'content') else str(response)
        
        logger.info(f"🔍 GPT-OSS-20B 원본 응답 ({len(raw_content)}자): {raw_content[:500]}...")
        
        # 후처리 (마크다운, 태그 제거)
        content = _clean_llm_output(raw_content)
        
        logger.info(f"🔍 후처리 후 응답 ({len(content)}자): {content[:300]}...")
        
        # 응답이 있으면 바로 사용
        if content and len(content) > 20:
            logger.info(f"✅ AI 추천 분석 완료 ({len(content)}자)")
            return {
                "portfolio_evaluation": content,
                "allocation_recommendation": "",
                "action_items": ""
            }
        
        # 후처리로 내용이 사라졌다면 원본 사용
        if raw_content and len(raw_content) > 20:
            logger.warning("후처리로 내용 손실, 원본 사용")
            return {
                "portfolio_evaluation": raw_content,
                "allocation_recommendation": "",
                "action_items": ""
            }
        
        logger.warning("AI 추천 응답이 비어있음")
        return {
            "portfolio_evaluation": "포트폴리오 분석 결과를 생성하지 못했습니다.",
            "allocation_recommendation": "",
            "action_items": ""
        }
        
    except Exception as e:
        logger.error(f"🚨 AI 추천 분석 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            "portfolio_evaluation": f"AI 분석 중 오류가 발생했습니다: {str(e)[:100]}",
            "allocation_recommendation": "",
            "action_items": ""
        }


def analyze_portfolio_full(
    portfolio_data: PortfolioData,
    llm_reasoning = None,
) -> AnalysisResult:
    """
    전체 포트폴리오 분석 (백테스팅 분석 + AI 추천)
    """
    # 백테스팅 분석
    backtest_result = analyze_backtest(portfolio_data, llm_reasoning)
    
    # AI 추천
    recommendation_result = analyze_recommendation(portfolio_data, llm_reasoning)
    
    return AnalysisResult(
        status="success",
        returns_analysis=backtest_result["returns_analysis"],
        risk_analysis=backtest_result["risk_analysis"],
        overall_evaluation=backtest_result["overall_evaluation"],
        portfolio_evaluation=recommendation_result["portfolio_evaluation"],
        allocation_recommendation=recommendation_result["allocation_recommendation"],
        action_items=recommendation_result["action_items"]
    )


# === API 호출용 편의 함수 ===

def analyze_from_dict(data: dict, llm_reasoning = None) -> AnalysisResult:
    """
    딕셔너리 데이터로부터 포트폴리오 분석을 수행합니다.
    프론트엔드에서 JSON으로 데이터를 보낼 때 사용합니다.
    """
    # 보유종목 파싱
    holdings = []
    for h in data.get("holdings", []):
        holdings.append(Holding(
            name=h.get("name", ""),
            weight=h.get("weight", 0),
            return_rate=h.get("return_rate"),
            sector=h.get("sector"),
            current_amount=h.get("current_amount")
        ))
    
    # 투자 가능 종목 파싱
    available_assets = None
    if data.get("available_assets"):
        available_assets = []
        for a in data.get("available_assets", []):
            available_assets.append(AvailableAsset(
                asset_code=a.get("asset_code", ""),
                asset_name=a.get("asset_name", ""),
                asset_type=a.get("asset_type", "ST"),
                sector=a.get("sector")
            ))
        logger.info(f"📋 투자 가능 종목 {len(available_assets)}개 로드됨")
    
    # 백테스팅 결과 파싱
    backtest = None
    if data.get("portfolio_return") is not None:
        backtest = BacktestResult(
            portfolio_return=data.get("portfolio_return", 0),
            market_return=data.get("market_return", 0),
            portfolio_mdd=data.get("max_drawdown", 0),
            market_mdd=data.get("market_drawdown", 0),
            initial_value=data.get("initial_value", 10000000),
            final_value=data.get("total_value", 10000000),
            period_years=data.get("period_years", 2)
        )
    
    # PortfolioData 생성
    portfolio_data = PortfolioData(
        total_value=data.get("total_value", 0),
        return_rate=data.get("return_rate", 0),
        holdings=holdings,
        backtest=backtest,
        available_assets=available_assets
    )
    
    return analyze_portfolio_full(portfolio_data, llm_reasoning)
