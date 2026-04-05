from pydantic import BaseModel
from typing import List, Optional

# 1. 검색 자동 완성 결과 스키마
class FsSearchAsset(BaseModel):
    code: str
    name: str
    dart_no: str

# 2. Financial Indicator 스키마
class FinancialIndicator(BaseModel):
    label: str
    value: float
    unit: Optional[str] = None

# 3. Financial Statement Unit 스키마 (기존 테이블용)
class FinancialStatementUnit(BaseModel):
    period: str
    sales: Optional[float]
    profit: Optional[float]
    assets: Optional[float]
    liabilities: Optional[float]
    equity: Optional[float]
    fcf: Optional[float] = None
    roe: Optional[float] = None

# 4. DividendInfo 스키마 (기존 배당금용)
class DividendInfo(BaseModel):
    period: str
    record_date: Optional[str] = None
    payment_date: Optional[str] = None
    amount: Optional[float] = None
    
# 5. ⭐️ NEW: 시각화 데이터 스키마들 ⭐️

class BaseChartData(BaseModel):
    """모든 차트 데이터의 기본 형식"""
    labels: List[str] = []

class QuarterlyData(BaseChartData):
    revenue: List[Optional[int]] = []
    op_income: List[Optional[int]] = []
    net_income: List[Optional[int]] = []
    # [수정] processing.py에서 반환하는 추가 필드 포함
    cogs: List[Optional[int]] = []        # 매출원가
    sga: List[Optional[int]] = []         # 판관비
    interest_exp: List[Optional[int]] = [] # 이자비용

class RevenueRatioData(BaseChartData):
    cogs_ratio: List[Optional[float]] = []
    sga_ratio: List[Optional[float]] = []
    op_income_ratio: List[Optional[float]] = []

class IcrData(BaseChartData):
    icr_ratio: List[Optional[float]] = []

class NetIncomeData(BaseChartData):
    net_income: List[Optional[int]] = []
    net_income_ratio: List[Optional[float]] = []

class GrowthData(BaseChartData):
    yoy_revenue_growth: List[Optional[float]] = []
    yoy_op_income_growth: List[Optional[float]] = []

class StabilityData(BaseChartData):
    debt_ratio: List[Optional[float]] = []
    current_ratio: List[Optional[float]] = []

# class DividendSummaryData(BaseChartData):
#     eps: List[Optional[float]] = []
#     dps: List[Optional[float]] = []
#     payout_ratio: List[Optional[float]] = []

class CashFlowTTMData(BaseChartData):
    fcf: List[Optional[int]] = []
    ocf: List[Optional[int]] = []
    icf: List[Optional[int]] = []
    ffcf: List[Optional[int]] = []
    # [수정] CAPEX 필드 추가
    capex: List[Optional[int]] = []

class AssetCompositionData(BaseChartData):
    total_assets: List[Optional[int]] = []
    current_assets: List[Optional[int]] = []
    non_current_assets: List[Optional[int]] = []

class EquityCompositionData(BaseChartData):
    total_equity: List[Optional[int]] = []
    capital_stock: List[Optional[int]] = []
    capital_surplus: List[Optional[int]] = []
    retained_earnings: List[Optional[int]] = []
    # [수정] 기타자본 필드 추가
    other_capital: List[Optional[int]] = []

class LiabilitiesCompositionData(BaseChartData):
    total_liabilities: List[Optional[int]] = []
    current_liabilities: List[Optional[int]] = []
    non_current_liabilities: List[Optional[int]] = []

class MarketCapData(BaseChartData):
    market_cap: List[Optional[float]] = []


class Visualizations(BaseModel):
    """12개 시각화 데이터를 담는 컨테이너"""
    quarterly: Optional[QuarterlyData] = None
    revenue_ratio: Optional[RevenueRatioData] = None
    icr: Optional[IcrData] = None
    net_income: Optional[NetIncomeData] = None
    growth: Optional[GrowthData] = None
    stability: Optional[StabilityData] = None
    # dividend_summary: Optional[DividendSummaryData] = None
    cash_flow_ttm: Optional[CashFlowTTMData] = None
    asset_composition: Optional[AssetCompositionData] = None
    equity_composition: Optional[EquityCompositionData] = None
    liabilities_composition: Optional[LiabilitiesCompositionData] = None
    # market_cap: Optional[MarketCapData] = None

# 6. 최종 시각화 데이터 응답 스키마
class FsVisualizationData(BaseModel):
    name: str
    code: str
    dart_no: str
    industry: str
    latest_period: str
    
    indicators: List[FinancialIndicator]
    statements: List[FinancialStatementUnit]
    dividends: List[DividendInfo]
    visualizations: Optional[Visualizations] = None