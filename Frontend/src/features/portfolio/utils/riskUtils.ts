import type { Portfolio } from "@/types/portfolio";

export interface RiskAssessment {
  level: string;
  color: string;
  description: string;
  breakdown: {
    주식: string;
    채권: string;
    현금: string;
  };
}

// 리스크 평가 함수
export const getRiskAssessment = (portfolio: Portfolio): RiskAssessment => {
  const total = portfolio.budget;
  const stockRatio =
    (portfolio.assets
      .filter((a) => a.asset_type === "ST" || a.asset_type === "EF")
      .reduce((sum, a) => sum + a.amount, 0) /
      total) *
    100;
  const bondRatio =
    (portfolio.assets
      .filter((a) => a.asset_type === "BD")
      .reduce((sum, a) => sum + a.amount, 0) /
      total) *
    100;
  const cashRatio =
    (portfolio.assets
      .filter((a) => a.asset_type === "CH")
      .reduce((sum, a) => sum + a.amount, 0) /
      total) *
    100;

  let riskLevel = "";
  let riskColor = "";
  let description = "";

  if (stockRatio >= 70) {
    riskLevel = "높은 리스크";
    riskColor = "text-market-negative";
    description =
      "주식 비중이 매우 높습니다. 높은 수익을 기대할 수 있지만, 변동성이 클 수 있습니다.";
  } else if (stockRatio >= 50) {
    riskLevel = "중상 리스크";
    riskColor = "text-[var(--wj-orange)]";
    description =
      "공격적인 포트폴리오입니다. 성장 가능성이 높지만 시장 변동에 주의가 필요합니다.";
  } else if (cashRatio >= 50) {
    riskLevel = "낮은 리스크";
    riskColor = "text-market-positive";
    description =
      "현금 비중이 높아 안정적이지만, 인플레이션 리스크를 고려해야 합니다.";
  } else if (bondRatio >= 40) {
    riskLevel = "중하 리스크";
    riskColor = "text-[var(--wj-blue)]";
    description = "채권 중심의 보수적인 포트폴리오입니다. 안정적인 수익을 추구합니다.";
  } else {
    riskLevel = "중간 리스크";
    riskColor = "text-[var(--wj-yellow)]";
    description = "균형잡힌 포트폴리오입니다. 위험과 수익의 적절한 조화를 이룹니다.";
  }

  return {
    level: riskLevel,
    color: riskColor,
    description,
    breakdown: {
      주식: stockRatio.toFixed(1),
      채권: bondRatio.toFixed(1),
      현금: cashRatio.toFixed(1),
    },
  };
};

