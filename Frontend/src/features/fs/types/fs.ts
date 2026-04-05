// 백엔드 /fs/{stockCode} API의 최종 응답 스키마

// 1. 검색 자동 완성 결과 스키마
export interface FsSearchAsset {
    code: string;       // 종목 코드 (예: "005930")
    name: string;       // 종목명 (예: "삼성전자")
    dart_no: string;    // DART 고유번호 (재무제표 조회에 사용됨)
}

// 2. 재무제표 시계열 데이터 (차트 및 테이블의 행/열 구성 요소)
export interface FinancialStatementUnit {
    period: string;       // 보고서 기간 (예: "2023.Q4", "2024.ANNUAL")
    sales: number | null;        // 매출액
    profit: number | null;       // 순이익 (당기순이익)
    assets: number | null;       // 총자산
    liabilities: number | null;  // 총부채
    equity: number | null;       // 총자본
    fcf: number | null;          // 잉여현금흐름 (Free Cash Flow)
    roe: number | null;          // ROE 값
}

// 3. 주요 재무 지표 (Summary Cards용)
export interface FinancialIndicator {
    label: string;        // 지표 이름 (예: "PER", "부채비율")
    value: number | null;        // 지표 값
    unit?: string;        // 단위 (예: "%", "배")
    trend?: 'up' | 'down' | 'flat'; 
}

// ⭐️ NEW: 시각화 데이터 인터페이스들 ⭐️

export interface BaseChartData {
    labels: string[];
}

export interface QuarterlyData extends BaseChartData {
    revenue: (number | null)[];
    op_income: (number | null)[];
    net_income: (number | null)[];
    cogs: (number | null)[];
    sga: (number | null)[];
    interest_exp: (number | null)[];
}

export interface RevenueRatioData extends BaseChartData {
    cogs_ratio: (number | null)[];
    sga_ratio: (number | null)[];
    op_income_ratio: (number | null)[];
}

export interface IcrData extends BaseChartData {
    icr_ratio: (number | null)[];
}

export interface NetIncomeData extends BaseChartData {
    net_income: (number | null)[];
    net_income_ratio: (number | null)[];
}

export interface GrowthData extends BaseChartData {
    yoy_revenue_growth: (number | null)[];
    yoy_op_income_growth: (number | null)[];
}

export interface StabilityData extends BaseChartData {
    debt_ratio: (number | null)[];
    current_ratio: (number | null)[];
}

export interface DividendSummaryData extends BaseChartData {
    eps: (number | null)[];
    dps: (number | null)[];
    payout_ratio: (number | null)[];
}

export interface CashFlowTTMData extends BaseChartData {
    fcf: (number | null)[];
    ocf: (number | null)[];
    icf: (number | null)[];
    ffcf: (number | null)[];
    capex: (number | null)[]; // FCF 계산에 사용되는 CAPEX 추가
}

export interface AssetCompositionData extends BaseChartData {
    total_assets: (number | null)[];
    current_assets: (number | null)[];
    non_current_assets: (number | null)[];
}

export interface EquityCompositionData extends BaseChartData {
    total_equity: (number | null)[];
    capital_stock: (number | null)[];
    capital_surplus: (number | null)[];
    retained_earnings: (number | null)[];
    other_capital: (number | null)[];
}

export interface LiabilitiesCompositionData extends BaseChartData {
    total_liabilities: (number | null)[];
    current_liabilities: (number | null)[];
    non_current_liabilities: (number | null)[];
}

// export interface MarketCapData extends BaseChartData {
//     market_cap: (number | null)[];
// }


export interface Visualizations {
    quarterly?: QuarterlyData;
    revenue_ratio?: RevenueRatioData;
    icr?: IcrData;
    net_income?: NetIncomeData;
    growth?: GrowthData;
    stability?: StabilityData;
    dividend_summary?: DividendSummaryData;
    cash_flow_ttm?: CashFlowTTMData;
    asset_composition?: AssetCompositionData;
    equity_composition?: EquityCompositionData;
    liabilities_composition?: LiabilitiesCompositionData;
    // market_cap?: MarketCapData;
}


// 4. 재무제표 상세 페이지 최종 데이터 스키마 (FsDetailPage가 기대하는 형식)
export interface FsVisualizationData {
    name: string;
    code: string;
    dart_no: string;
    industry: string;
    latest_period: string; 
    
    indicators: FinancialIndicator[]; 
    statements: FinancialStatementUnit[]; 
    dividends: { period: string, record_date: string | null, payment_date: string | null, amount: number | null }[]; // 백엔드의 DividendInfo 스키마와 일치하도록 수정
    visualizations?: Visualizations; // ⭐️ NEW: 시각화 데이터 필드 추가
}