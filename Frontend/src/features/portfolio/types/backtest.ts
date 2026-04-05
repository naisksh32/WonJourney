// 백테스팅 관련 타입 정의

export type RebalancingPeriod = "none" | "monthly" | "quarterly" | "yearly";

export interface BacktestProgress {
  current: number;
  total: number;
  is_loading: boolean;
}

export interface BacktestDateRange {
  start: string;
  end: string;
}

export interface BacktestChartData {
  date: string; // YYYY-MM-DD 형식
  코스피200: number | null;
  [portfolioName: string]: string | number | boolean | null | undefined;
  isRebalance?: boolean;
  isPrediction?: boolean; // 예측 데이터 여부
  isScenario?: boolean; // 시나리오 데이터 여부
}

export interface BacktestMetrics {
  finalKospi: number;
  finalPortfolio: number;
  kospiReturn: string;
  portfolioReturn: string;
  kospiMaxDrawdown: string;
  portfolioMaxDrawdown: string;
}

export interface BacktestState {
  loading: boolean;
  data: BacktestChartData[];
  years: number;
  rebalancingPeriod: RebalancingPeriod;
  hasRun: boolean;
  excludedAssetsMessage: string | null;
  progress: BacktestProgress | null;
  actualBudget: number | null;
  dateRange: BacktestDateRange | null;
  kospiMaxDrawdownPeriod: { startDate: string; endDate: string } | null;
}

