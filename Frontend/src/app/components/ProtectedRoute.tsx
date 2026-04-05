import { Navigate } from "react-router-dom";
import { useState, useEffect } from "react";
import { useAuth } from "@/features/auth";

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export default function ProtectedRoute({ children }: ProtectedRouteProps) {
  console.log("[ProtectedRoute] 컴포넌트 렌더링 시작");
  
  // useAuth를 직접 사용 (AuthProvider로 감싸져 있으므로 안전)
  const { user, isInitialized } = useAuth();
  console.log("[ProtectedRoute] ✅ useAuth 정상 호출, user:", user, "isInitialized:", isInitialized);

  // 초기화가 완료되지 않았으면 로딩 표시
  if (!isInitialized) {
    console.log("[ProtectedRoute] ⏳ AuthProvider 초기화 대기 중...");
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="inline-block w-16 h-16 border-4 border-[var(--brand-main)] border-t-transparent rounded-full animate-spin mb-4"></div>
          <p className="text-muted-foreground">로딩 중...</p>
        </div>
      </div>
    );
  }

  // 초기화 완료 후 user 확인
  if (!user) {
    console.log("[ProtectedRoute] 로그인하지 않은 사용자, 랜딩 페이지로 리다이렉트");
    // 로그인하지 않은 경우 서비스 소개 페이지로 리다이렉트
    return <Navigate to="/" replace />;
  }

  console.log("[ProtectedRoute] ✅ 로그인된 사용자, 페이지 접근 허용");
  return <>{children}</>;
}

