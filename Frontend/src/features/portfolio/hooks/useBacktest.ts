import { useState, useEffect, useCallback, useMemo } from "react";
import { getPortfolioBacktest } from "@/features/portfolio/api/portfolioApi";
import { calculateMaxDrawdown, calculateMaxDrawdownPeriod } from "@/features/portfolio/utils/backtestUtils";
import type {
  BacktestState,
  BacktestChartData,
  BacktestMetrics,
  BacktestDateRange,
  RebalancingPeriod,
} from "@/features/portfolio/types/backtest";
import type { Portfolio } from "@/features/portfolio/App";

interface UseBacktestProps {
  portfolios: Portfolio[];
  selectedPortfolioId: string;
  isAnalysisMode: boolean;
  selectedPortfolio: Portfolio | undefined;
}

interface UseBacktestReturn {
  backtestState: BacktestState;
  backtestMetrics: BacktestMetrics | null;
  handleRunBacktest: () => Promise<void>;
  setBacktestYears: (years: number) => void;
  setRebalancingPeriod: (period: RebalancingPeriod) => void;
  resetBacktest: () => void;
}

// 날짜 포맷팅 함수들
const formatDateFromYYYYMMDD = (dateStr: string): string => {
  if (!dateStr || dateStr.length !== 8) return "";
  const year = dateStr.substring(0, 4);
  const month = dateStr.substring(4, 6);
  const day = dateStr.substring(6, 8);
  return `${year}년 ${parseInt(month)}월 ${parseInt(day)}일`;
};

const formatDateFromYYYYMMDDDash = (dateStr: string): string => {
  if (!dateStr) return "";
  const [year, month, day] = dateStr.split("-");
  return `${year}년 ${parseInt(month)}월 ${parseInt(day)}일`;
};

export function useBacktest({
  portfolios,
  selectedPortfolioId,
  isAnalysisMode,
  selectedPortfolio,
}: UseBacktestProps): UseBacktestReturn {
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<BacktestChartData[]>([]);
  const [years, setBacktestYears] = useState(0);
  const [rebalancingPeriod, setRebalancingPeriod] = useState<RebalancingPeriod>("none");
  const [hasRun, setHasRun] = useState(false);
  const [excludedAssetsMessage, setExcludedAssetsMessage] = useState<string | null>(null);
  const [progress, setProgress] = useState<{ current: number; total: number; is_loading: boolean } | null>(null);
  const [actualBudget, setActualBudget] = useState<number | null>(null);
  const [dateRange, setDateRange] = useState<BacktestDateRange | null>(null);
  const [kospiMaxDrawdownPeriod, setKospiMaxDrawdownPeriod] = useState<{ startDate: string; endDate: string } | null>(null);

  const backtestState: BacktestState = useMemo(
    () => ({
      loading,
      data,
      years,
      rebalancingPeriod,
      hasRun,
      excludedAssetsMessage,
      progress,
      actualBudget,
      dateRange,
      kospiMaxDrawdownPeriod,
    }),
    [loading, data, years, rebalancingPeriod, hasRun, excludedAssetsMessage, progress, actualBudget, dateRange, kospiMaxDrawdownPeriod]
  );

  // 백테스팅 실행
  const handleRunBacktest = useCallback(async () => {
    const currentPortfolio = portfolios.find((p) => p.id === selectedPortfolioId);
    if (!currentPortfolio?.portfolio_id) return;
    
    // 기간이 0(없음)이면 실행하지 않음
    if (years === 0) {
      return;
    }

    try {
      setLoading(true);
      setProgress({ current: 0, total: 10, is_loading: true });
      setExcludedAssetsMessage(null);
      setHasRun(false);
      setData([]);
      const days = years * 365;

      const backtestResult = await getPortfolioBacktest(
        currentPortfolio.portfolio_id,
        days,
        rebalancingPeriod
      );

      // 실제 백테스팅 금액 저장
      const actualBudgetValue = backtestResult.metadata?.actual_budget || currentPortfolio.budget;
      setActualBudget(actualBudgetValue);

      // 제외된 자산 메시지 설정
      if (backtestResult.metadata && backtestResult.metadata.excluded_assets.length > 0) {
        const excludedNames = backtestResult.metadata.excluded_assets.join(", ");
        setExcludedAssetsMessage(
          `다음 상품들은 선택한 기간에 상장되지 않아 백테스팅에서 제외되었습니다: ${excludedNames}`
        );
      } else {
        setExcludedAssetsMessage(null);
      }

      // kospi_daily 데이터 확인
      if (!backtestResult.kospi_daily || backtestResult.kospi_daily.length === 0) {
        console.error("백테스팅 실패: 코스피200 데이터가 없습니다.", backtestResult);
        setData([]);
        setProgress({ current: 0, total: 10, is_loading: false });
        setLoading(false);
        return;
      }

      // 리밸런싱 날짜 목록
      const rebalanceDates = backtestResult.metadata?.rebalance_dates || [];
      const rebalanceDatesSet = new Set(rebalanceDates);

      // 일별 데이터를 차트 형식으로 변환
      const chartData: BacktestChartData[] = backtestResult.kospi_daily.map((kospiItem, idx) => {
        const dateStr = kospiItem.date;
        const year = dateStr.substring(0, 4);
        const month = dateStr.substring(4, 6);
        const day = dateStr.substring(6, 8);
        const dateKey = `${year}-${month}-${day}`;

        const portfolioItem = backtestResult.portfolio_daily[idx];
        const portfolioValue = portfolioItem?.value || 100;
        const portfolioAmount = (portfolioValue / 100) * actualBudgetValue;
        const kospiAmount = (kospiItem.value / 100) * actualBudgetValue;

        return {
          date: dateKey,
          코스피200: kospiAmount,
          [currentPortfolio.name]: portfolioAmount,
          isRebalance: rebalanceDatesSet.has(dateStr),
        };
      });

      // 날짜 범위 설정
      // 사용자가 요청한 기간을 우선 표시 (요청한 기간대로 표시)
      const requestedStartDate = backtestResult.metadata?.requested_start_date;
      const requestedEndDate = backtestResult.metadata?.requested_end_date;
      const actualStartDate = backtestResult.metadata?.actual_start_date;
      const actualEndDate = backtestResult.metadata?.actual_end_date;

      let dateRangeValue: BacktestDateRange;
      // 요청한 날짜를 우선 사용 (사용자가 선택한 기간대로 표시)
      if (requestedStartDate && requestedEndDate) {
        dateRangeValue = {
          start: formatDateFromYYYYMMDD(requestedStartDate),
          end: formatDateFromYYYYMMDD(requestedEndDate),
        };
      } else if (actualStartDate && actualEndDate) {
        // 요청한 날짜가 없으면 실제 수집된 날짜 사용
        dateRangeValue = {
          start: formatDateFromYYYYMMDD(actualStartDate),
          end: formatDateFromYYYYMMDD(actualEndDate),
        };
      } else {
        // 둘 다 없으면 차트 데이터의 첫/마지막 날짜 사용
        const firstDate = chartData[0]?.date || "";
        const lastDate = chartData[chartData.length - 1]?.date || "";
        dateRangeValue = {
          start: formatDateFromYYYYMMDDDash(firstDate),
          end: formatDateFromYYYYMMDDDash(lastDate),
        };
      }

      setData(chartData);
      setDateRange(dateRangeValue);
      setHasRun(true);
      setProgress({ current: 10, total: 10, is_loading: false });
    } catch (error) {
      console.error("백테스팅 실패:", error);
      setData([]);
      setProgress({ current: 0, total: 10, is_loading: false });
    } finally {
      setLoading(false);
    }
  }, [portfolios, selectedPortfolioId, years, rebalancingPeriod]);

  // 백테스팅 성과 계산
  const backtestMetrics = useMemo<BacktestMetrics | null>(() => {
    if (!hasRun || data.length === 0 || !selectedPortfolio) {
      return null;
    }

    const firstData = data[0];
    const initialPortfolioValue = firstData?.[selectedPortfolio.name] || 0;
    const initialKospiValue = firstData?.코스피200 || 0;
    const initialBudget = actualBudget || initialPortfolioValue || initialKospiValue || selectedPortfolio.budget;

    const finalData = data[data.length - 1];
    const finalKospi = finalData?.코스피200 || initialBudget;
    const finalPortfolio = finalData?.[selectedPortfolio.name] || initialBudget;

    const kospiReturn = (((finalKospi - initialBudget) / initialBudget) * 100).toFixed(2);
    const portfolioReturn = isNaN(finalPortfolio) ? "0.00" : (((finalPortfolio - initialBudget) / initialBudget) * 100).toFixed(2);

    const kospiData = data.map((d) => d.코스피200);
    const portfolioData = data.map((d) => d[selectedPortfolio.name] as number);

    const kospiMaxDrawdown = calculateMaxDrawdown(kospiData.map((v) => (v / initialBudget) * 100));
    const portfolioMaxDrawdown = calculateMaxDrawdown(portfolioData.map((v) => (v / initialBudget) * 100));

    return {
      finalKospi,
      finalPortfolio,
      kospiReturn,
      portfolioReturn,
      kospiMaxDrawdown,
      portfolioMaxDrawdown,
    };
  }, [data, selectedPortfolio, hasRun, actualBudget]);

  // 코스피 최대 낙폭 구간 계산 (별도 useEffect로 분리)
  useEffect(() => {
    if (!hasRun || data.length === 0) {
      setKospiMaxDrawdownPeriod(null);
      return;
    }

    const mddPeriod = calculateMaxDrawdownPeriod(data, "코스피200");
    setKospiMaxDrawdownPeriod(mddPeriod);
  }, [data, hasRun]);

  // 백테스팅 초기화
  const resetBacktest = useCallback(() => {
    setData([]);
    setHasRun(false);
    setProgress(null);
    setExcludedAssetsMessage(null);
    setActualBudget(null);
    setDateRange(null);
    setKospiMaxDrawdownPeriod(null);
  }, []);

  // SSE 진행률 수신
  useEffect(() => {
    if (!loading) return;

    const eventSource = new EventSource("/api/v1/backtesting/progress/stream", {
      withCredentials: true,
    });

    eventSource.onmessage = (event) => {
      try {
        const parsedData = JSON.parse(event.data);
        if (parsedData.type === "progress") {
          setProgress({
            current: parsedData.current,
            total: parsedData.total,
            is_loading: parsedData.is_loading,
          });
        }
      } catch (error) {
        console.error("SSE 메시지 파싱 오류:", error);
      }
    };

    eventSource.onerror = (error) => {
      console.error("SSE 연결 오류:", error);
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [loading]);

  // 분석 모드 진입 시 자동 백테스팅 실행 비활성화 (사용자가 수동으로 실행하도록 변경)

  return {
    backtestState,
    backtestMetrics,
    handleRunBacktest,
    setBacktestYears,
    setRebalancingPeriod,
    resetBacktest,
  };
}

