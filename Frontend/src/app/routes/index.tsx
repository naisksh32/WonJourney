import { createBrowserRouter } from "react-router-dom";
import MainLayout from "@/app/layout/MainLayout";
import { AuthProvider } from "@/features/auth";
import ProtectedRoute from "@/app/components/ProtectedRoute";
import LandingPage from "@/app/pages/LandingPage";

import PortfolioDashboardPage from "@/features/portfolio/pages/PortfolioDashboardPage";
import PortfolioCreationPage from "@/features/portfolio/pages/PortfolioCreationPage";
import PortfolioEditPage from "@/features/portfolio/pages/PortfolioEditPage";
import PortfolioAnalysisPage from "@/features/portfolio/pages/PortfolioAnalysisPage";
import NewsPage from "@/features/news/pages/NewsPage";
import MarketPage from "@/features/market/pages/MarketPage";
import FsAnalysisPage from "@/features/fs/pages/FsAnalysisPage";
import LearningPage from "@/features/learning/pages/LearningPage";
import LearningDetailPage from "@/features/learning/pages/LearningDetailPage";
import { KakaoCallbackPage } from "@/features/auth";
import OnboardingPage from "@/features/users/pages/OnboardingPage";
import HomePage from "@/app/pages/HomePage";
import AntDesignExamplesPage from "@/app/pages/AntDesignExamplesPage";
import AdminPage from "@/app/pages/AdminPage";

import NotFoundPage from "@/app/errors/NotFoundPage";
import GeneralErrorPage from "@/app/errors/GeneralErrorPage";

// AuthProvider로 감싼 MainLayout
function MainLayoutWithAuth() {
  return (
    <AuthProvider>
      <MainLayout />
    </AuthProvider>
  );
}

export const router = createBrowserRouter([
  // 랜딩 페이지 (로그인 전 메인 페이지, MainLayout 없음)
  {
    path: "/",
    element: (
      <AuthProvider>
        <LandingPage />
      </AuthProvider>
    ),
    errorElement: <GeneralErrorPage />,
  },
  
  // 인증 관련 라우트 (로그인 불필요, 하지만 AuthProvider 필요)
  {
    path: "/auth/kakao/callback",
    element: (
      <AuthProvider>
        <KakaoCallbackPage />
      </AuthProvider>
    ),
    errorElement: <GeneralErrorPage />,
  },
  
  // 메인 레이아웃 (로그인 필요 페이지들)
  {
    path: "/app",
    element: <MainLayoutWithAuth />,
    errorElement: <GeneralErrorPage />,
    children: [
      // 온보딩 (최초 로그인 시 관심 산업 선택)
      {
        path: "onboarding",
        element: (
          <ProtectedRoute>
            <OnboardingPage />
          </ProtectedRoute>
        )
      },

      // 홈 페이지
      {
        path: "home",
        element: (
          <ProtectedRoute>
            <HomePage />
          </ProtectedRoute>
        )
      },
      // 로그인 필요 페이지들
      {
        index: true,
        element: (
          <ProtectedRoute>
            <NewsPage />
          </ProtectedRoute>
        )
      },
      {
        path: "news",
        element: (
          <ProtectedRoute>
            <NewsPage />
          </ProtectedRoute>
        )
      },
      {
        path: "learning",
        element: (
          <ProtectedRoute>
            <LearningPage />
          </ProtectedRoute>
        )
      },
      {
        path: "learning/:lessonId",
        element: (
          <ProtectedRoute>
            <LearningDetailPage />
          </ProtectedRoute>
        )
      },
      {
        path: "market",
        element: (
          <ProtectedRoute>
            <MarketPage />
          </ProtectedRoute>
        )
      },
      {
        path: "fs",
        element: (
          <ProtectedRoute>
            <FsAnalysisPage />
          </ProtectedRoute>
        )
      },
      {
        path: "portfolio/create",
        element: (
          <ProtectedRoute>
            <PortfolioCreationPage />
          </ProtectedRoute>
        )
      },
      {
        path: "portfolio/edit/:id",
        element: (
          <ProtectedRoute>
            <PortfolioEditPage />
          </ProtectedRoute>
        )
      },
      {
        path: "portfolio/analysis/:portfolioId",
        element: (
          <ProtectedRoute>
            <PortfolioAnalysisPage />
          </ProtectedRoute>
        )
      },
      {
        path: "portfolio",
        element: (
          <ProtectedRoute>
            <PortfolioDashboardPage />
          </ProtectedRoute>
        )
      },
      // Ant Design 예제 페이지 (임시, 개발용)
      {
        path: "examples",
        element: <AntDesignExamplesPage />
      },
      // 관리자 페이지
      {
        path: "admin",
        element: (
          <ProtectedRoute>
            <AdminPage />
          </ProtectedRoute>
        )
      },

      { path: "*", element: <NotFoundPage /> },   // ⭐ 404 처리
    ],
  },
]);
