import { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import PortfolioCreation from "@/features/portfolio/components/creation/PortfolioCreation";
import {
  getPortfolioById,
  updatePortfolio,
} from "@/features/portfolio/api/portfolioApi";
import type { PortfolioRequest } from "@/types/portfolio";
import { Card } from "antd";

export default function PortfolioEditPage() {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [initialData, setInitialData] = useState<{
    portfolioId?: number;
    portfolioName: string;
    budget: number;
    assets: any[];
  } | null>(null);

  // 🔥 포트폴리오 데이터 불러오기
  useEffect(() => {
    const fetchPortfolio = async () => {
      if (!id) {
        setError("포트폴리오 ID가 없습니다.");
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const portfolio = await getPortfolioById(parseInt(id));
        
        setInitialData({
          portfolioId: portfolio.portfolio_id,
          portfolioName: portfolio.name,
          budget: portfolio.budget,
          assets: portfolio.assets,
        });
        
        setError(null);
      } catch (err: any) {
        console.error("포트폴리오 조회 실패:", err);
        setError("포트폴리오를 불러오는데 실패했습니다.");
      } finally {
        setLoading(false);
      }
    };

    fetchPortfolio();
  }, [id]);

  // 🔥 포트폴리오 수정
  const handleUpdatePortfolio = async (req: PortfolioRequest) => {
    if (!id) {
      alert("포트폴리오 ID가 없습니다.");
      return;
    }

    try {
      await updatePortfolio(parseInt(id), req);
      console.log("포트폴리오 수정 완료");
      alert("포트폴리오 수정 완료!");
      navigate("/app/portfolio"); // 대시보드로 이동
    } catch (err: any) {
      console.error("포트폴리오 수정 실패:", err);
      const errorMessage = err.response?.data?.message || "수정 실패!";
      alert(errorMessage);
    }
  };

  // 로딩 중
  if (loading) {
    return (
      <div className="container mx-auto p-8">
        <Card className="p-12 text-center">
          <p className="text-muted-foreground">포트폴리오를 불러오는 중...</p>
        </Card>
      </div>
    );
  }

  // 에러 발생
  if (error || !initialData) {
    return (
      <div className="container mx-auto p-8">
        <Card className="p-12 text-center">
          <p className="text-[var(--status-danger)]">{error || "포트폴리오를 찾을 수 없습니다."}</p>
          <button
            onClick={() => navigate("/app/portfolio")}
            className="mt-4 px-4 py-2 bg-[var(--wj-blue)] text-white rounded hover:opacity-90"
          >
            대시보드로 돌아가기
          </button>
        </Card>
      </div>
    );
  }

  return (
    <PortfolioCreation
      mode="edit"
      initialData={initialData}
      onUpdatePortfolio={handleUpdatePortfolio}
    />
  );
}

