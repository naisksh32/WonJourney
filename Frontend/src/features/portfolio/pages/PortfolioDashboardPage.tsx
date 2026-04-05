import { useState, useEffect } from "react";
import { PortfolioDashboard } from "@/features/portfolio/components/PortfolioDashboard";
import {
  getPortfolioList,
  getPortfolioById,
  deletePortfolio,
  getDefaultPortfolio,
} from "@/features/portfolio/api/portfolioApi";
import type { Portfolio } from "@/types/portfolio";
import { Card } from "antd";

export default function PortfolioDashboardPage() {
  const [portfolios, setPortfolios] = useState<Portfolio[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 포트폴리오 목록 불러오기 (상세 정보는 선택 시 로드)
  useEffect(() => {
    const fetchPortfolios = async () => {
      try {
        setLoading(true);
        
        // 목록만 먼저 조회 (빠른 로딩)
        const portfolioList = await getPortfolioList();
        
        if (portfolioList.length === 0) {
          setPortfolios([]);
          setError(null);
          setLoading(false);
          return;
        }

        // 목록 정보만으로 기본 포트폴리오 객체 생성 (상세 정보는 나중에 로드)
        const portfolioListOnly: Portfolio[] = portfolioList.map((item) => ({
          id: item.portfolio_id.toString(),
          portfolio_id: item.portfolio_id,
          name: item.name,
          budget: 0, // 나중에 로드
          assets: [], // 나중에 로드
          createdAt: item.created_at || new Date().toISOString(),
        }));

        setPortfolios(portfolioListOnly);
        setError(null);
      } catch (err: any) {
        console.error("포트폴리오 조회 실패:", err);
        setError("포트폴리오를 불러오는데 실패했습니다.");
      } finally {
        setLoading(false);
      }
    };

    fetchPortfolios();
  }, []);

  // 포트폴리오 삭제
  const handleDeletePortfolio = async (id: string) => {
    try {
      const portfolio = portfolios.find((p) => p.id === id);
      if (!portfolio || !portfolio.portfolio_id) {
        throw new Error("포트폴리오를 찾을 수 없습니다.");
      }

      await deletePortfolio(portfolio.portfolio_id);
      
      // 포트폴리오 목록 다시 불러오기
      const portfolioList = await getPortfolioList();
      
      if (portfolioList.length === 0) {
        setPortfolios([]);
        return;
      }

      // 각 포트폴리오의 상세 정보 조회
      const portfolioDetails = await Promise.all(
        portfolioList.map((item) => getPortfolioById(item.portfolio_id))
      );

      setPortfolios(portfolioDetails);
    } catch (err) {
      console.error("포트폴리오 삭제 실패:", err);
      throw err; // 에러를 상위로 전달하여 Modal.confirm에서 처리
    }
  };

  // 로딩 중
  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <Card className="p-12 text-center">
          <p className="text-gray-500">포트폴리오를 불러오는 중...</p>
        </Card>
      </div>
    );
  }

  // 에러 발생
  if (error) {
    return (
      <div className="container mx-auto p-6">
        <Card className="p-12 text-center">
          <p className="text-[var(--status-danger)]">{error}</p>
        </Card>
      </div>
    );
  }

  return (
    <PortfolioDashboard
      portfolios={portfolios}
      onDeletePortfolio={handleDeletePortfolio}
    />
  );
}
