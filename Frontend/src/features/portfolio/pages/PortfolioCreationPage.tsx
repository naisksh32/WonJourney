import { useNavigate } from "react-router-dom";
import PortfolioCreation from "@/features/portfolio/components/creation/PortfolioCreation";
import { createPortfolio } from "@/features/portfolio/api/portfolioApi";
import type { PortfolioRequest } from "@/types/portfolio";

export default function PortfolioCreationPage() {
  const navigate = useNavigate();

  const handleCreatePortfolio = async (req: PortfolioRequest) => {
    try {
      const result = await createPortfolio(req);
      console.log("포트폴리오 생성 완료:", result);
      alert("포트폴리오 저장 완료!");
      navigate("/app/portfolio"); // 대시보드로 이동
    } catch (err: any) {
      console.error("포트폴리오 저장 실패:", err);
      const errorMessage = err.response?.data?.message || "저장 실패!";
      alert(errorMessage);
    }
  };

  return <PortfolioCreation onCreatePortfolio={handleCreatePortfolio} />;
}
