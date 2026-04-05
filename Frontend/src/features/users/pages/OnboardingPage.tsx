import React from "react";
import { useNavigate } from "react-router-dom";
import InterestSelectionModal from "../components/InterestSelectionModal";

export default function OnboardingPage() {
  const navigate = useNavigate();

  const handleComplete = () => {
    // 관심 산업 선택 완료 후 뉴스 페이지로 이동
    navigate("/app/news", { replace: true });
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <InterestSelectionModal
        isOpen={true}
        onClose={() => {}} // 최초 로그인 시 닫기 불가
        onComplete={handleComplete}
        isFirstTime={true}
      />
    </div>
  );
}

