import type { Portfolio } from "@/types/portfolio";
import { getPortfolioBacktest } from "@/features/portfolio/api/portfolioApi";

// 백테스팅 데이터 생성 함수 (더미 데이터 - 호환성 유지)
export const generateBacktestData = (portfolio: Portfolio) => {
  const stockRatio =
    portfolio.assets
      .filter((a) => a.asset_type === "ST" || a.asset_type === "EF")
      .reduce((sum, a) => sum + a.amount, 0) / portfolio.budget;

  const bondRatio =
    portfolio.assets
      .filter((a) => a.asset_type === "BD")
      .reduce((sum, a) => sum + a.amount, 0) / portfolio.budget;

  const data = [];
  const months = [
    "1월",
    "2월",
    "3월",
    "4월",
    "5월",
    "6월",
    "7월",
    "8월",
    "9월",
    "10월",
    "11월",
    "12월",
  ];

  // 코스피200 시뮬레이션 (변동성 큼)
  let kospi = 100;
  // 포트폴리오 시뮬레이션 (주식/채권 비율에 따라 변동)
  let portfolioValue = 100;

  for (let i = 0; i < 12; i++) {
    // 코스피200: -3% ~ +5% 변동
    const kospiChange = Math.random() * 8 - 3;
    kospi = kospi * (1 + kospiChange / 100);

    // 포트폴리오: 주식 비중에 따라 변동폭 조정
    const portfolioChange = kospiChange * stockRatio * 0.8 + bondRatio * 0.5;
    portfolioValue = portfolioValue * (1 + portfolioChange / 100);

    data.push({
      month: months[i],
      코스피200: parseFloat(kospi.toFixed(2)),
      [portfolio.name]: parseFloat(portfolioValue.toFixed(2)),
    });
  }

  return data;
};

// 최대 낙폭 계산
export const calculateMaxDrawdown = (data: number[]) => {
  let maxDrawdown = 0;
  let peak = data[0];

  for (const value of data) {
    if (value > peak) peak = value;
    const drawdown = ((peak - value) / peak) * 100;
    if (drawdown > maxDrawdown) maxDrawdown = drawdown;
  }

  return maxDrawdown.toFixed(2);
};

// 최대 낙폭 구간 계산 (MDD 공식: peak에서 trough까지의 구간)
// 전체 기간에서 peak를 추적하고, peak에서 최대 낙폭이 발생한 trough까지의 구간 반환
export const calculateMaxDrawdownPeriod = (
  data: Array<{ date: string; [key: string]: any }>,
  dataKey: string
): { startDate: string; endDate: string } | null => {
  if (!data || data.length === 0) return null;

  let maxDrawdown = 0;
  let peakIndex = 0;
  let troughIndex = 0;
  let currentPeakIndex = 0;
  let currentPeak = data[0][dataKey] as number;

  // MDD 공식: 전체 기간에서 peak를 추적하며 최대 낙폭 구간 찾기
  for (let i = 0; i < data.length; i++) {
    const value = data[i][dataKey] as number;
    if (!value || value <= 0 || isNaN(value)) continue;

    // 새로운 peak 발견 시 업데이트
    if (value > currentPeak) {
      currentPeak = value;
      currentPeakIndex = i;
    }

    // 현재 peak에서의 낙폭 계산
    const drawdown = ((currentPeak - value) / currentPeak) * 100;

    // 최대 낙폭 업데이트
    if (drawdown > maxDrawdown) {
      maxDrawdown = drawdown;
      peakIndex = currentPeakIndex;
      troughIndex = i;
    }
  }

  if (maxDrawdown === 0) return null;

  // peak에서 trough까지의 구간 반환
  return {
    startDate: data[peakIndex].date,
    endDate: data[troughIndex].date,
  };
};

