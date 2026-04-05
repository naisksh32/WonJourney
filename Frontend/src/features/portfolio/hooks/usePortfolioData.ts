import { useState, useEffect, useCallback } from "react";
import { getPortfolioValue, getPortfolioAssets } from "@/features/portfolio/api/portfolioApi";
import { usePortfolioContext } from "@/features/portfolio/contexts/PortfolioContext";
import type { Portfolio } from "@/features/portfolio/App";

interface UsePortfolioDataProps {
  selectedPortfolio: Portfolio | undefined;
}

interface UsePortfolioDataReturn {
  isLoading: boolean;
  isRefreshing: boolean;
  lastUpdated: Date | null;
  handleRefresh: () => void;
}

export function usePortfolioData({ selectedPortfolio }: UsePortfolioDataProps): UsePortfolioDataReturn {
  const [isLoading, setIsLoading] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const {
    selectedPortfolio: contextPortfolio,
    portfolioValue: contextPortfolioValue,
    setSelectedPortfolio: setContextPortfolio,
    setPortfolioValue: setContextPortfolioValue,
    setAssetValues: setContextAssetValues,
    hasPortfolioData,
  } = usePortfolioContext();

  // 데이터 가져오기 함수
  const fetchPortfolioData = useCallback(
    async (showLoading = false) => {
      if (!selectedPortfolio?.portfolio_id) return;

      try {
        if (showLoading) setIsRefreshing(true);

        const [valueResult, assetsResult] = await Promise.all([
          getPortfolioValue(selectedPortfolio.portfolio_id),
          getPortfolioAssets(selectedPortfolio.portfolio_id),
        ]);

        const portfolioValueData = {
          currentValue: valueResult.total_current,
          returnRate: valueResult.return_rate,
        };

        setContextPortfolioValue(portfolioValueData);
        setContextAssetValues(assetsResult);
        setLastUpdated(new Date());
      } catch (error) {
        console.error("데이터 로드 실패:", error);
        setContextPortfolioValue(null);
        setContextAssetValues([]);
      } finally {
        if (showLoading) setIsRefreshing(false);
      }
    },
    [selectedPortfolio?.portfolio_id, setContextPortfolioValue, setContextAssetValues]
  );

  // 수동 새로고침 함수
  const handleRefresh = useCallback(() => {
    fetchPortfolioData(true);
  }, [fetchPortfolioData]);

  // 컴포넌트 마운트 시 또는 selectedPortfolio 변경 시 Context 데이터 확인
  useEffect(() => {
    if (selectedPortfolio?.portfolio_id) {
      if (hasPortfolioData(selectedPortfolio.portfolio_id)) {
        setContextPortfolio(selectedPortfolio);
        setIsLoading(false);
        return;
      }
      setContextPortfolio(selectedPortfolio);
    }
  }, [selectedPortfolio, setContextPortfolio, hasPortfolioData]);

  // 포트폴리오 데이터 로드 (포트폴리오 변경 시)
  useEffect(() => {
    if (!selectedPortfolio?.portfolio_id) {
      setContextPortfolioValue(null);
      setContextAssetValues([]);
      setIsLoading(false);
      return;
    }

    if (selectedPortfolio.portfolio_id && hasPortfolioData(selectedPortfolio.portfolio_id)) {
      setIsLoading(false);
      if (contextPortfolio?.portfolio_id !== selectedPortfolio.portfolio_id) {
        setContextPortfolio(selectedPortfolio);
      }
      return;
    }

    if (contextPortfolio?.portfolio_id && contextPortfolio.portfolio_id !== selectedPortfolio.portfolio_id) {
      setContextPortfolioValue(null);
      setContextAssetValues([]);
    }

    setIsLoading(true);
    fetchPortfolioData(false).finally(() => {
      setIsLoading(false);
    });
  }, [
    selectedPortfolio,
    contextPortfolio,
    contextPortfolioValue,
    setContextPortfolioValue,
    setContextAssetValues,
    setContextPortfolio,
    hasPortfolioData,
    fetchPortfolioData,
  ]);

  // 실시간 가격 업데이트 (30초마다)
  useEffect(() => {
    if (!selectedPortfolio?.portfolio_id) return;

    const interval = setInterval(() => {
      fetchPortfolioData();
    }, 30000);

    return () => clearInterval(interval);
  }, [selectedPortfolio, fetchPortfolioData]);

  return {
    isLoading,
    isRefreshing,
    lastUpdated,
    handleRefresh,
  };
}

