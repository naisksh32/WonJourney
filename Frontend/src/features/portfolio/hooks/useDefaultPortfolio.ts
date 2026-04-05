import { useState, useEffect, useCallback } from "react";
import { getDefaultPortfolio, setDefaultPortfolio } from "@/features/portfolio/api/portfolioApi";
import type { Portfolio } from "@/features/portfolio/App";

interface UseDefaultPortfolioReturn {
  defaultPortfolioId: number | null;
  handleSetDefault: (portfolio: Portfolio) => Promise<void>;
  initializeSelectedPortfolio: (
    portfolios: Portfolio[],
    currentSelectedId: string,
    setSelectedId: (id: string) => void,
    hasPortfolioData: (id: number) => boolean
  ) => Promise<void>;
  refreshDefaultPortfolio: () => Promise<number | null>;
}

export function useDefaultPortfolio(): UseDefaultPortfolioReturn {
  const [defaultPortfolioId, setDefaultPortfolioId] = useState<number | null>(null);

  // 대표 포트폴리오 조회
  const fetchDefaultPortfolio = useCallback(async () => {
    try {
      const defaultId = await getDefaultPortfolio();
      setDefaultPortfolioId(defaultId);
      return defaultId;
    } catch (error) {
      console.error("대표 포트폴리오 조회 실패:", error);
      return null;
    }
  }, []);

  useEffect(() => {
    fetchDefaultPortfolio();
  }, [fetchDefaultPortfolio]);

  // 대표 포트폴리오 설정
  const handleSetDefault = useCallback(async (portfolio: Portfolio) => {
    if (!portfolio.portfolio_id) return;
    try {
      await setDefaultPortfolio(portfolio.portfolio_id);
      setDefaultPortfolioId(portfolio.portfolio_id);
    } catch (error) {
      console.error("대표 포트폴리오 설정 실패:", error);
    }
  }, []);

  // 포트폴리오 목록이 로드되면 초기 선택 (대표 포트폴리오 우선)
  const initializeSelectedPortfolio = useCallback(
    async (
      portfolios: Portfolio[],
      currentSelectedId: string,
      setSelectedId: (id: string) => void,
      hasPortfolioData: (id: number) => boolean
    ) => {
      if (portfolios.length > 0 && !currentSelectedId) {
        try {
          const defaultPortfolioIdValue = await getDefaultPortfolio();

          let targetPortfolio: Portfolio | undefined;
          if (defaultPortfolioIdValue) {
            targetPortfolio = portfolios.find((p) => p.portfolio_id === defaultPortfolioIdValue);
          }

          if (!targetPortfolio) {
            targetPortfolio = portfolios[0];
          }

          setSelectedId(targetPortfolio.id);

          if (targetPortfolio.portfolio_id && hasPortfolioData(targetPortfolio.portfolio_id)) {
            // Context에 이미 데이터가 있으면 로딩하지 않음
            // 이 부분은 부모 컴포넌트에서 처리
          }
        } catch (error) {
          console.error("대표 포트폴리오 조회 실패:", error);
          const firstPortfolio = portfolios[0];
          setSelectedId(firstPortfolio.id);
        }
      }
    },
    []
  );

  return {
    defaultPortfolioId,
    handleSetDefault,
    initializeSelectedPortfolio,
    refreshDefaultPortfolio: fetchDefaultPortfolio,
  };
}

