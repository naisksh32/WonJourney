import { useNavigate } from "react-router-dom";
import { Button } from "antd";
import { useAuth } from "@/features/auth";
import { LoginModal } from "@/features/auth";
import { useState, useEffect } from "react";
import { LayoutDashboard } from "lucide-react";

export default function LandingPage() {
  const navigate = useNavigate();
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [hasCheckedAuth, setHasCheckedAuth] = useState(false);
  
  console.log("[LandingPage] 컴포넌트 렌더링 시작");
  
  // useAuth를 직접 사용 (AuthProvider로 감싸져 있으므로 안전)
  const { user, isInitialized } = useAuth();
  console.log("[LandingPage] ✅ useAuth 정상 호출, user:", user, "isInitialized:", isInitialized);

  // 로그인된 경우 뉴스 페이지로 리다이렉트 (초기화 완료 후 한 번만 실행)
  useEffect(() => {
    // 초기화가 완료되지 않았으면 대기
    if (!isInitialized) {
      console.log("[LandingPage] ⏳ AuthProvider 초기화 대기 중...");
      return;
    }
    
    // 이미 체크했으면 다시 체크하지 않음
    if (hasCheckedAuth) {
      console.log("[LandingPage] 이미 인증 체크 완료, 스킵");
      return;
    }
    
    console.log("[LandingPage] 인증 상태 확인 시작, user:", user, "isInitialized:", isInitialized);
    
    // 초기화가 완료되고 user가 있으면 리다이렉트
    if (user) {
      console.log("[LandingPage] ✅ 로그인된 사용자 감지, 뉴스 페이지로 리다이렉트");
      setHasCheckedAuth(true);
      navigate("/app/news", { replace: true });
    } else {
      // 로그인되지 않은 경우
      console.log("[LandingPage] 로그인되지 않은 사용자, 랜딩 페이지 유지");
      setHasCheckedAuth(true);
    }
  }, [user, isInitialized, navigate, hasCheckedAuth]);

  const handleLoginClick = () => {
    setIsLoginModalOpen(true);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-surface flex flex-col">
      {/* 간단한 상단 네비게이션 (로그인 전) */}
      <nav className="bg-card border-b border-border text-card-foreground backdrop-blur-lg relative z-50 h-16 flex items-center justify-between px-8">
        <div
          className="flex items-center gap-3 cursor-pointer select-none"
          onClick={() => navigate("/")}
        >
          <div className="w-10 h-10 bg-[var(--brand-main)] rounded-xl flex items-center justify-center">
            <LayoutDashboard className="h-5 w-5 text-[var(--brand-main-foreground)]" />
          </div>
          <h2 className="text-[var(--brand-main)] font-semibold">WONJourney</h2>
        </div>
        <Button
          onClick={handleLoginClick}
          type="primary"
          className="rounded-full"
        >
          로그인
        </Button>
      </nav>

      {/* 메인 컨텐츠 */}
      <div className="flex-1 flex items-center justify-center px-6 py-20 pt-32">
        <div className="max-w-4xl mx-auto text-center">
          {/* 로고 */}
          <div className="mb-8">
            <div className="inline-flex items-center justify-center w-20 h-20 bg-[var(--brand-main)] rounded-2xl mb-6">
              <span className="text-4xl">🌱</span>
            </div>
            <h1 className="text-5xl md:text-6xl font-bold text-foreground mb-4">
              WONJourney
            </h1>
            <p className="text-xl md:text-2xl text-muted-foreground mb-2">
              건강한 자산습관 만들기
            </p>
            <p className="text-base md:text-lg text-muted-foreground">
              클릭 한번으로 시작해볼까요?
            </p>
          </div>

          {/* 주요 기능 소개 */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12 mt-16">
            <div className="p-6 bg-card rounded-xl border border-border">
              <div className="text-3xl mb-3">📰</div>
              <h3 className="text-lg font-semibold mb-2 text-foreground">
                맞춤형 뉴스
              </h3>
              <p className="text-sm text-muted-foreground">
                관심 산업에 맞는 핵심 뉴스를 AI가 정리해드립니다
              </p>
            </div>
            <div className="p-6 bg-card rounded-xl border border-border">
              <div className="text-3xl mb-3">📊</div>
              <h3 className="text-lg font-semibold mb-2 text-foreground">
                포트폴리오 관리
              </h3>
              <p className="text-sm text-muted-foreground">
                나만의 투자 포트폴리오를 만들고 관리하세요
              </p>
            </div>
            <div className="p-6 bg-card rounded-xl border border-border">
              <div className="text-3xl mb-3">📚</div>
              <h3 className="text-lg font-semibold mb-2 text-foreground">
                학습 콘텐츠
              </h3>
              <p className="text-sm text-muted-foreground">
                단계별 학습으로 투자 지식을 쌓아가세요
              </p>
            </div>
          </div>

          {/* 로그인 버튼 */}
          <Button
            onClick={handleLoginClick}
            size="large"
            type="primary"
            className="rounded-full px-8 py-6 text-lg font-semibold"
          >
            로그인하기
          </Button>
        </div>
      </div>

      {/* 로그인 모달 */}
      <LoginModal
        isOpen={isLoginModalOpen}
        onClose={() => setIsLoginModalOpen(false)}
      />
    </div>
  );
}

