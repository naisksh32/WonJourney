import { useMemo, useState, useCallback, useEffect } from "react";
import { Card, Alert, Button, Select } from "antd";
import { BacktestChart } from "./BacktestChart";
import { getPortfolioPrediction } from "@/features/portfolio/api/portfolioApi";
import { Loader2, TrendingUp } from "lucide-react";
import type { BacktestChartData, BacktestMetrics, BacktestDateRange, RebalancingPeriod } from "@/features/portfolio/types/backtest";
import type { Portfolio } from "@/features/portfolio/App";

interface BacktestResultsProps {
  backtestData: BacktestChartData[];
  backtestMetrics: BacktestMetrics | null;
  excludedAssetsMessage: string | null;
  selectedPortfolio: Portfolio;
  dateRange: BacktestDateRange | null;
  backtestYears: number;
  rebalancingPeriod: RebalancingPeriod;
  actualBudget: number | null; // 실제 백테스팅에 사용된 예산 (제외된 자산 반영)
  kospiMaxDrawdownPeriod: { startDate: string; endDate: string } | null; // 코스피 최대 낙폭 구간
  // 예측 관련 props (PortfolioDashboard에서 관리)
  predictionData?: BacktestChartData[];
  showPrediction?: boolean;
  predictionDays?: number; // 예측 기간 (PortfolioDashboard에서 관리)
  onSetPredictionData?: (data: BacktestChartData[]) => void;
  onSetShowPrediction?: (show: boolean) => void;
  onPredictReady?: (handlePredict: () => void, isPredicting: boolean) => void;
}

export function BacktestResults({
  backtestData,
  backtestMetrics,
  excludedAssetsMessage,
  selectedPortfolio,
  dateRange,
  backtestYears,
  rebalancingPeriod,
  actualBudget,
  kospiMaxDrawdownPeriod,
  predictionData: externalPredictionData,
  showPrediction: externalShowPrediction,
  predictionDays: externalPredictionDays,
  onSetPredictionData,
  onSetShowPrediction,
  onPredictReady,
}: BacktestResultsProps) {
  // 예측 관련 상태 (외부에서 관리되면 외부 것을 사용, 아니면 내부 상태 사용)
  const [internalPredictionData, setInternalPredictionData] = useState<BacktestChartData[]>([]);
  const [internalShowPrediction, setInternalShowPrediction] = useState(false);
  const [isPredicting, setIsPredicting] = useState(false);
  const [internalPredictionDays, setInternalPredictionDays] = useState<number>(365); // 기본값: 1년

  const predictionData = externalPredictionData ?? internalPredictionData;
  const showPrediction = externalShowPrediction ?? internalShowPrediction;
  const predictionDays = externalPredictionDays ?? internalPredictionDays;
  
  const setPredictionData = onSetPredictionData ?? setInternalPredictionData;
  const setShowPrediction = onSetShowPrediction ?? setInternalShowPrediction;
  
  // backtestMetrics가 null일 수 있으므로 기본값 설정
  const {
    finalKospi = 0,
    finalPortfolio = 0,
    kospiReturn = "0.00",
    portfolioReturn = "0.00",
    kospiMaxDrawdown = "0.00",
    portfolioMaxDrawdown = "0.00",
  } = backtestMetrics || {};

  const portfolioMDD = parseFloat(portfolioMaxDrawdown);
  const kospiMDD = parseFloat(kospiMaxDrawdown);
  const portfolioRet = parseFloat(portfolioReturn);
  const kospiRet = parseFloat(kospiReturn);

  // 연도별 수익률 계산
  const calculateYearlyReturns = useMemo(() => {
    if (!backtestData || backtestData.length === 0) {
      return {
        portfolio: { annualized: 0, best: 0, worst: 0 },
        kospi: { annualized: 0, best: 0, worst: 0 },
      };
    }

    const initialBudget = actualBudget || selectedPortfolio.budget;
    const firstData = backtestData[0];
    const initialPortfolioValue = firstData?.[selectedPortfolio.name] || initialBudget;
    const initialKospiValue = firstData?.코스피200 || initialBudget;

    // 연도별 데이터 그룹화
    const yearlyData: { [year: string]: { portfolio: number[]; kospi: number[] } } = {};
    
    backtestData.forEach((item) => {
      const year = item.date.substring(0, 4);
      if (!yearlyData[year]) {
        yearlyData[year] = { portfolio: [], kospi: [] };
      }
      yearlyData[year].portfolio.push(item[selectedPortfolio.name] as number);
      yearlyData[year].kospi.push(item.코스피200);
    });

    // 연도별 수익률 계산
    const portfolioYearlyReturns: number[] = [];
    const kospiYearlyReturns: number[] = [];

    const sortedYears = Object.keys(yearlyData).sort();
    let prevPortfolioValue = initialPortfolioValue;
    let prevKospiValue = initialKospiValue;

    sortedYears.forEach((year) => {
      const yearData = yearlyData[year];
      if (yearData.portfolio.length > 0 && yearData.kospi.length > 0) {
        const yearEndPortfolio = yearData.portfolio[yearData.portfolio.length - 1];
        const yearEndKospi = yearData.kospi[yearData.kospi.length - 1];
        
        const portfolioYearReturn = ((yearEndPortfolio - prevPortfolioValue) / prevPortfolioValue) * 100;
        const kospiYearReturn = ((yearEndKospi - prevKospiValue) / prevKospiValue) * 100;
        
        portfolioYearlyReturns.push(portfolioYearReturn);
        kospiYearlyReturns.push(kospiYearReturn);
        
        prevPortfolioValue = yearEndPortfolio;
        prevKospiValue = yearEndKospi;
      }
    });

    // 연평균 수익률 (복리 기준)
    const years = backtestYears || sortedYears.length;
    const portfolioAnnualized = years > 0 
      ? (Math.pow(finalPortfolio / initialPortfolioValue, 1 / years) - 1) * 100 
      : 0;
    const kospiAnnualized = years > 0 
      ? (Math.pow(finalKospi / initialKospiValue, 1 / years) - 1) * 100 
      : 0;

    // 최고/최저 연 수익률
    const portfolioBest = portfolioYearlyReturns.length > 0 
      ? Math.max(...portfolioYearlyReturns) 
      : 0;
    const portfolioWorst = portfolioYearlyReturns.length > 0 
      ? Math.min(...portfolioYearlyReturns) 
      : 0;
    const kospiBest = kospiYearlyReturns.length > 0 
      ? Math.max(...kospiYearlyReturns) 
      : 0;
    const kospiWorst = kospiYearlyReturns.length > 0 
      ? Math.min(...kospiYearlyReturns) 
      : 0;

    return {
      portfolio: {
        annualized: portfolioAnnualized,
        best: portfolioBest,
        worst: portfolioWorst,
      },
      kospi: {
        annualized: kospiAnnualized,
        best: kospiBest,
        worst: kospiWorst,
      },
    };
  }, [backtestData, selectedPortfolio, actualBudget, backtestYears, finalPortfolio, finalKospi]);

  // 룰베이스 분석 텍스트 생성
  const getAnalysisText = () => {
    const initialBudget = actualBudget || selectedPortfolio.budget;
    const finalAmount = finalPortfolio; // finalPortfolio는 이미 실제 금액 값
    
    let analysis = `최종 금액은 `;
    analysis += `₩${Math.round(finalAmount).toLocaleString("ko-KR")} `;
    analysis += `(${portfolioRet >= 0 ? "+" : ""}${portfolioReturn}%) 입니다.\n\n`;
    
    analysis += `- 같은 기간동안 시장의 수익률은 ${kospiReturn}%로 `;
    if (portfolioRet > kospiRet) {
      analysis += `시장보다 높은 수익률을 기록했습니다.\n\n`;
    } else {
      analysis += `시장보다 낮은 수익률을 기록했습니다.\n\n`;
    }
    
    analysis += `- 하지만 벤치마크(코스피200)의 최대 낙폭은 ${kospiMaxDrawdown}%로, 포트폴리오 최대 낙폭은 ${portfolioMaxDrawdown}%로 `;
    if (portfolioMDD > kospiMDD) {
      analysis += `벤치마크보다 높아 위험도가 높습니다.`;
    } else {
      analysis += `벤치마크보다 낮아 안정적입니다.`;
    }
    
    return analysis;
  };

  // 예측하기 버튼 핸들러
  const handlePredict = useCallback(async () => {
    if (!selectedPortfolio || isPredicting) return;

    // 숨기기 선택 시 예측 선만 숨김
    if (predictionDays === 0) {
      setShowPrediction(false);
      return;
    }

    setIsPredicting(true);
    try {
      const portfolioId = parseInt(selectedPortfolio.id);
      // 백테스팅 기간 계산 (년 -> 일)
      const backtestDays = (backtestYears || 4) * 365;
      const predictionResult = await getPortfolioPrediction(portfolioId, predictionDays, backtestDays);

      // 백테스팅 데이터의 마지막 날짜와 포트폴리오 값 가져오기
      const lastBacktestData = backtestData[backtestData.length - 1];
      const lastBacktestDate = lastBacktestData?.date; // YYYY-MM-DD 형식
      const lastPortfolioValue = lastBacktestData?.[selectedPortfolio.name] as number || finalPortfolio;
      const lastKospiValue = lastBacktestData?.코스피200 as number || finalKospi;

      console.log("[BacktestResults] 예측 데이터 변환 시작");
      console.log("[BacktestResults] 백테스팅 마지막 포인트:", {
        date: lastBacktestDate,
        portfolioValue: lastPortfolioValue,
        kospiValue: lastKospiValue
      });
      console.log("[BacktestResults] 백엔드 예측 데이터 (첫 3개):", predictionResult.portfolio_daily.slice(0, 3));

      // 백엔드에서 이미 첫 번째 날짜를 백테스팅 마지막 날짜로 설정하고 첫 번째 값을 백테스팅 마지막 값으로 설정했음
      // 예측 데이터를 BacktestChartData 형식으로 변환
      const formattedPredictionData: BacktestChartData[] = predictionResult.portfolio_daily.map((item, idx) => {
        // 날짜 형식 변환 (YYYYMMDD -> YYYY-MM-DD)
        const dateStr = item.date;
        const formattedDate = dateStr.length === 8
          ? `${dateStr.substring(0, 4)}-${dateStr.substring(4, 6)}-${dateStr.substring(6, 8)}`
          : item.date;

        // 백엔드에서 이미 첫 번째 포인트를 백테스팅 마지막 날짜와 값으로 설정했으므로 그대로 사용
        // 단, 날짜 형식만 통일
        return {
          date: formattedDate,
          코스피200: null, // 예측 구간에서는 KOSPI 표시 안 함
          [selectedPortfolio.name]: item.value, // 백엔드에서 이미 스케일링되어 있고 첫 번째 값은 백테스팅 마지막 값
          isRebalance: false,
          isPrediction: true,
        };
      });

      console.log("[BacktestResults] 변환된 예측 데이터 (첫 3개):", formattedPredictionData.slice(0, 3));

      // 시나리오 데이터도 변환 (50개 시나리오)
      const formattedScenarios: BacktestChartData[][] = [];
      if (predictionResult.portfolio_scenarios && Array.isArray(predictionResult.portfolio_scenarios)) {
        predictionResult.portfolio_scenarios.forEach((scenario: any[]) => {
          const formattedScenario = scenario.map((item, idx) => {
            const dateStr = item.date;
            const formattedDate = dateStr.length === 8
              ? `${dateStr.substring(0, 4)}-${dateStr.substring(4, 6)}-${dateStr.substring(6, 8)}`
              : item.date;

            // 백엔드에서 이미 첫 번째 포인트를 백테스팅 마지막 값으로 설정했으므로 그대로 사용
            return {
              date: formattedDate,
              코스피200: null, // 시나리오에서는 KOSPI 표시 안 함
              [selectedPortfolio.name]: item.value, // 백엔드에서 이미 스케일링되어 있고 첫 번째 값은 백테스팅 마지막 값
              isRebalance: false,
              isPrediction: true,
              isScenario: true, // 시나리오임을 표시
            };
          });
          formattedScenarios.push(formattedScenario);
        });
      }

      setPredictionData({
        mean: formattedPredictionData,
        scenarios: formattedScenarios,
      } as any);
      setShowPrediction(true);
    } catch (error) {
      console.error("예측 데이터 가져오기 실패:", error);
      alert("예측 데이터를 가져오는 중 오류가 발생했습니다.");
    } finally {
      setIsPredicting(false);
    }
  }, [selectedPortfolio, isPredicting, backtestData, finalPortfolio, finalKospi, predictionDays, setPredictionData, setShowPrediction]);

  // handlePredict를 외부로 노출 (BacktestSettings에서 사용)
  useEffect(() => {
    if (onPredictReady) {
      onPredictReady(handlePredict, isPredicting);
    }
  }, [onPredictReady, handlePredict, isPredicting]);

  return (
    <>
      <BacktestChart
        compareData={backtestData}
        selectedPortfolioName={selectedPortfolio.name}
        comparePortfolioIds={[]}
        portfolios={[]}
        initialBudget={actualBudget || selectedPortfolio.budget}
        dateRange={dateRange || undefined}
        requestedYears={backtestYears}
        kospiMaxDrawdownPeriod={kospiMaxDrawdownPeriod}
        predictionData={predictionData}
        showPrediction={showPrediction}
        excludedAssetsMessage={excludedAssetsMessage}
        backtestMetrics={backtestMetrics}
        selectedPortfolio={selectedPortfolio}
        actualBudget={actualBudget}
        calculateYearlyReturns={calculateYearlyReturns}
      />
    </>
  );
}