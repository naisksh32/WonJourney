import axios from "axios";
import type {
  Portfolio,
  PortfolioRequest,
  PortfolioAsset,
} from "@/types/portfolio";

const API_BASE_URL = import.meta.env.VITE_API_URL 
  ? `${import.meta.env.VITE_API_URL}/v1`
  : "http://localhost:8000/api/v1";

// API 응답 타입
interface ApiResponse<T> {
  status: "success" | "error";
  data: T;
  message?: string;
}

interface PortfolioDetailData {
  portfolio_id: number;
  name: string;
  assets: Array<{
    asset_code: string | null;
    asset_name: string | null;
    asset_type: "ST" | "EF" | "BD" | "CH";
    sector: string | null;
    purchase_price: number;
    quantity: number;
    purchased_at: string | null;
  }>;
}

// -------------------------
// 포트폴리오 목록 조회
// -------------------------
export const getPortfolioList = async (): Promise<
  Array<{ portfolio_id: number; name: string; created_at: string | null }>
> => {
  const response = await axios.get<
    ApiResponse<Array<{ portfolio_id: number; name: string; created_at: string | null }>>
  >(`${API_BASE_URL}/portfolios/list`, {
    withCredentials: true,
  });

  return response.data.data;
};

// -------------------------
// 포트폴리오 상세 조회 헬퍼 함수
// -------------------------
const transformPortfolioData = (data: PortfolioDetailData): Portfolio => {
  const assets: PortfolioAsset[] = data.assets.map((asset, index) => ({
    id: `${data.portfolio_id}-${index}`,
    asset_code: asset.asset_code,
    asset_name: asset.asset_name || asset.asset_code || "알 수 없음",
    asset_type: asset.asset_type,
    sector: asset.sector,
    purchase_price: asset.purchase_price,
    quantity: asset.quantity,
    purchased_at: asset.purchased_at,
    amount: asset.purchase_price * asset.quantity,
  }));

  const budget = assets.reduce((sum, asset) => sum + asset.amount, 0);

  return {
    id: data.portfolio_id.toString(),
    portfolio_id: data.portfolio_id,
    name: data.name,
    budget,
    assets,
    createdAt: new Date().toISOString(), // TODO: 백엔드에서 created_at 추가 필요
  };
};

// -------------------------
// 최신 포트폴리오 조회
// -------------------------
export const getLatestPortfolio = async (): Promise<Portfolio> => {
  const response = await axios.get<ApiResponse<PortfolioDetailData>>(
    `${API_BASE_URL}/portfolios/latest`,
    {
      withCredentials: true,
    }
  );

  return transformPortfolioData(response.data.data);
};

// -------------------------
// 특정 포트폴리오 조회
// -------------------------
export const getPortfolioById = async (
  portfolioId: number
): Promise<Portfolio> => {
  const response = await axios.get<ApiResponse<PortfolioDetailData>>(
    `${API_BASE_URL}/portfolios/${portfolioId}`,
    {
      withCredentials: true,
    }
  );

  return transformPortfolioData(response.data.data);
};

// -------------------------
// 포트폴리오 생성
// -------------------------
export const createPortfolio = async (
  data: PortfolioRequest
): Promise<{ portfolio_id: number }> => {
  const response = await axios.post<
    ApiResponse<{ portfolio_id: number; user_id: number; portfolio_name: string }>
  >(`${API_BASE_URL}/portfolios`, data, {
    withCredentials: true,
  });

  return {
    portfolio_id: response.data.data.portfolio_id,
  };
};

// -------------------------
// 포트폴리오 수정
// -------------------------
export const updatePortfolio = async (
  portfolioId: number,
  data: PortfolioRequest
): Promise<{ portfolio_id: number }> => {
  const response = await axios.patch<
    ApiResponse<{ portfolio_id: number; user_id: number; portfolio_name: string }>
  >(`${API_BASE_URL}/portfolios/${portfolioId}`, data, {
    withCredentials: true,
  });

  return {
    portfolio_id: response.data.data.portfolio_id,
  };
};

// -------------------------
// 포트폴리오 삭제
// -------------------------
export const deletePortfolio = async (portfolioId: number): Promise<void> => {
  await axios.delete(`${API_BASE_URL}/portfolios/${portfolioId}`, {
    withCredentials: true,
  });
};

// -------------------------
// 포트폴리오 백테스팅
// -------------------------
export const getPortfolioBacktest = async (
  portfolioId: number,
  days: number = 180,
  rebalancingPeriod: "none" | "monthly" | "quarterly" | "yearly" = "none"
): Promise<{
  kospi_monthly: Array<{ date: string; value: number }>;
  kospi_daily: Array<{ date: string; value: number }>;
  portfolio_monthly: Array<{ date: string; value: number }>;
  portfolio_daily: Array<{ date: string; value: number }>;
  metadata?: {
    excluded_assets: string[];
    filtered_count: number;
    total_count: number;
    excluded_amount?: number;  // 제외된 자산의 총 금액
    actual_budget?: number;    // 실제 백테스팅에 사용된 금액
    rebalance_dates?: string[];  // 리밸런싱 날짜 목록 (YYYYMMDD 형식)
    requested_start_date?: string;  // 요청한 시작 날짜 (YYYYMMDD 형식)
    requested_end_date?: string;  // 요청한 종료 날짜 (YYYYMMDD 형식)
    actual_start_date?: string;  // 실제 수집된 시작 날짜 (YYYYMMDD 형식)
    actual_end_date?: string;  // 실제 수집된 종료 날짜 (YYYYMMDD 형식)
  };
}> => {
  const response = await axios.get<
    ApiResponse<{
      kospi_monthly: Array<{ date: string; value: number }>;
      kospi_daily: Array<{ date: string; value: number }>;
      portfolio_monthly: Array<{ date: string; value: number }>;
      portfolio_daily: Array<{ date: string; value: number }>;
      metadata?: {
        excluded_assets: string[];
        filtered_count: number;
        total_count: number;
      };
    }>
  >(`/api/v1/backtesting/${portfolioId}?days=${days}&rebalancing_period=${rebalancingPeriod}`, {
    withCredentials: true,
  });

  return response.data.data;
};

// -------------------------
// 포트폴리오 예측 (머신러닝)
// POST /api/v1/backtesting/{portfolio_id}/predict
// -------------------------
export const getPortfolioPrediction = async (
  portfolioId: number,
  predictionDays: number = 365, // 예측 기간 (일), 기본 1년
  backtestDays: number = 365 // 백테스팅 기간 (일), 예측에 사용할 데이터 기간
): Promise<{
  portfolio_daily: Array<{ date: string; value: number }>;
  kospi_daily: Array<{ date: string; value: number }>;
  metadata?: {
    prediction_start_date?: string; // 예측 시작 날짜 (YYYYMMDD 형식)
    prediction_end_date?: string; // 예측 종료 날짜 (YYYYMMDD 형식)
  };
}> => {
  const response = await axios.post<
    ApiResponse<{
      portfolio_daily: Array<{ date: string; value: number }>;
      kospi_daily: Array<{ date: string; value: number }>;
      metadata?: {
        prediction_start_date?: string;
        prediction_end_date?: string;
      };
    }>
  >(
    `/api/v1/backtesting/${portfolioId}/predict?days=${predictionDays}&backtest_days=${backtestDays}`,
    {},
    {
      withCredentials: true,
    }
  );

  return response.data.data;
};

// -------------------------
// 포트폴리오 현재가치
// -------------------------
export const getPortfolioValue = async (
  portfolioId: number
): Promise<{
  total_purchase: number;
  total_current: number;
  return_rate: number;
}> => {
  const response = await axios.get<
    ApiResponse<{
      total_purchase: number;
      total_current: number;
      return_rate: number;
    }>
  >(`${API_BASE_URL}/portfolios/${portfolioId}/value`, {
    withCredentials: true,
  });

  return response.data.data;
};

// -------------------------
// 자산별 현황
// -------------------------
export interface AssetValue {
  asset_name: string;
  asset_type: string;
  purchase_price: number;
  current_price: number;
  quantity: number;
  purchase_amount: number;
  current_amount: number;
  return_rate: number;
}

export const getPortfolioAssets = async (
  portfolioId: number
): Promise<AssetValue[]> => {
  const response = await axios.get<ApiResponse<AssetValue[]>>(
    `${API_BASE_URL}/portfolios/${portfolioId}/assets`,
    { withCredentials: true }
  );

  return response.data.data;
};

// -------------------------
// AI 포트폴리오 분석 (GPT-OSS-20B)
// -------------------------
const MODEL_SERVER_URL = "http://localhost:5001";

export interface HoldingItem {
  name: string;
  weight: number;
  return_rate?: number;
  sector?: string;
  current_amount?: number;
}

export interface AvailableAsset {
  asset_code: string;
  asset_name: string;
  asset_type: string; // ST(주식), EF(ETF), BD(채권), CH(현금)
  sector?: string;
}

export interface PortfolioAnalysisRequest {
  total_value: number;
  initial_value: number;
  return_rate: number;
  portfolio_return: number;
  market_return: number;
  max_drawdown: number;
  market_drawdown: number;
  period_years: number;
  holdings: HoldingItem[];
  available_assets?: AvailableAsset[]; // DB에 있는 투자 가능한 종목 목록
}

export interface PortfolioAnalysisResponse {
  status: "success" | "error";
  // 백테스팅 분석 결과
  returns_analysis: string;
  risk_analysis: string;
  overall_evaluation: string;
  // AI 추천
  portfolio_evaluation: string;
  allocation_recommendation: string;
  action_items: string;
  // 에러
  error?: string;
}

export const getAIPortfolioAnalysis = async (
  request: PortfolioAnalysisRequest
): Promise<PortfolioAnalysisResponse> => {
  const response = await axios.post<PortfolioAnalysisResponse>(
    `${MODEL_SERVER_URL}/portfolio/analyze`,
    request
  );
  return response.data;
};

// -------------------------
// 투자 가능 종목 목록 조회 (Market API)
// -------------------------
export const getAvailableAssets = async (): Promise<AvailableAsset[]> => {
  try {
    const response = await axios.get(`${API_BASE_URL}/market/assets`);
    const assets = response.data?.data || [];
    return assets.map((a: Record<string, unknown>) => ({
      asset_code: a.asset_code as string,
      asset_name: a.asset_name as string,
      asset_type: a.asset_type as string,
      sector: a.sector as string | undefined,
    }));
  } catch (error) {
    console.error("투자 가능 종목 목록 조회 실패:", error);
    return [];
  }
};

// -------------------------
// 마이데이터로 포트폴리오 생성
// -------------------------
export const createPortfolioFromMyData = async (
  portfolioName: string
): Promise<{ portfolio_id: number }> => {
  const response = await axios.post<ApiResponse<{ portfolio_id: number }>>(
    `${API_BASE_URL}/portfolios/my-data/create`,
    { portfolio_name: portfolioName },
    {
      withCredentials: true,
    }
  );

  return {
    portfolio_id: response.data.data.portfolio_id,
  };
};

// -------------------------
// 대표 포트폴리오 설정
// -------------------------
export const setDefaultPortfolio = async (portfolioId: number): Promise<void> => {
  await axios.put(
    `${API_BASE_URL}/portfolios/${portfolioId}/default`,
    {},
    {
      withCredentials: true,
    }
  );
};

// -------------------------
// 대표 포트폴리오 조회
// -------------------------
export const getDefaultPortfolio = async (): Promise<number | null> => {
  try {
    const response = await axios.get<ApiResponse<{ portfolio_id: number | null }>>(
      `${API_BASE_URL}/portfolios/default`,
      {
        withCredentials: true,
      }
    );
    return response.data.data.portfolio_id;
  } catch (error) {
    console.error("대표 포트폴리오 조회 실패:", error);
    return null;
  }
};
