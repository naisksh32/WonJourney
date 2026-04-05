import {
  createContext,
  useContext,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import type { Portfolio } from "@/types/portfolio";
import type { AssetValue } from "@/features/portfolio/api/portfolioApi";

interface PortfolioValue {
  currentValue: number;
  returnRate: number;
}

interface PortfolioContextType {
  // 선택된 포트폴리오
  selectedPortfolio: Portfolio | null;
  setSelectedPortfolio: (portfolio: Portfolio | null) => void;
  
  // 포트폴리오 가치 정보
  portfolioValue: PortfolioValue | null;
  setPortfolioValue: (value: PortfolioValue | null) => void;
  
  // 자산별 현황
  assetValues: AssetValue[];
  setAssetValues: (values: AssetValue[]) => void;
  
  // 포트폴리오 ID로 데이터 초기화
  clearPortfolioData: () => void;
  
  // 특정 포트폴리오 ID의 데이터가 있는지 확인
  hasPortfolioData: (portfolioId: number) => boolean;
}

const PortfolioContext = createContext<PortfolioContextType | undefined>(undefined);

export function PortfolioProvider({ children }: { children: ReactNode }) {
  const [selectedPortfolio, setSelectedPortfolio] = useState<Portfolio | null>(null);
  const [portfolioValue, setPortfolioValue] = useState<PortfolioValue | null>(null);
  const [assetValues, setAssetValues] = useState<AssetValue[]>([]);

  const clearPortfolioData = useCallback(() => {
    setSelectedPortfolio(null);
    setPortfolioValue(null);
    setAssetValues([]);
  }, []);

  const hasPortfolioData = useCallback((portfolioId: number) => {
    return selectedPortfolio?.portfolio_id === portfolioId && portfolioValue !== null;
  }, [selectedPortfolio, portfolioValue]);

  return (
    <PortfolioContext.Provider
      value={{
        selectedPortfolio,
        setSelectedPortfolio,
        portfolioValue,
        setPortfolioValue,
        assetValues,
        setAssetValues,
        clearPortfolioData,
        hasPortfolioData,
      }}
    >
      {children}
    </PortfolioContext.Provider>
  );
}

export function usePortfolioContext() {
  const context = useContext(PortfolioContext);
  
  if (context === undefined) {
    throw new Error("usePortfolioContext는 PortfolioProvider 내부에서만 사용할 수 있습니다.");
  }
  
  return context;
}

