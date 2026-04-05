import React, { createContext, useContext, useState, useEffect, ReactNode } from "react";
import type { User } from "../types/auth";

interface AuthContextType {
  user: User | null;
  isInitialized: boolean; // 초기화 완료 여부
  login: (userData: User) => void;
  logout: () => void;
  updateUser: (userData: User) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isInitialized, setIsInitialized] = useState(false);

  console.log("[AuthProvider] 컴포넌트 마운트 시작, isInitialized:", isInitialized);

  // 초기 로드 시 localStorage에서 사용자 정보 가져오기
  useEffect(() => {
    console.log("[AuthProvider] useEffect 실행 - localStorage 확인 시작");
    const userInfo = localStorage.getItem("user_info");
    if (userInfo) {
      try {
        const parsedUser = JSON.parse(userInfo);
        setUser(parsedUser);
        console.log("[AuthProvider] ✅ localStorage에서 사용자 정보 로드 성공:", parsedUser);
      } catch (error) {
        console.error("[AuthProvider] ❌ 사용자 정보 파싱 오류:", error);
        localStorage.removeItem("user_info");
      }
    } else {
      console.log("[AuthProvider] localStorage에 사용자 정보 없음");
    }
    
    // 초기화 완료 플래그 설정
    setIsInitialized(true);
    console.log("[AuthProvider] ✅ AuthProvider 초기화 완료, isInitialized: true");
  }, []);

  const login = (userData: User) => {
    setUser(userData);
    localStorage.setItem("user_info", JSON.stringify(userData));
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem("user_info");
    localStorage.removeItem("session_id");
  };

  const updateUser = (userData: User) => {
    setUser(userData);
    localStorage.setItem("user_info", JSON.stringify(userData));
  };

  console.log("[AuthProvider] 렌더링, user 상태:", user, "isInitialized:", isInitialized);

  return (
    <AuthContext.Provider value={{ user, isInitialized, login, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  
  if (context === undefined) {
    // 상세한 에러 로그 추가
    const errorMessage = "useAuth는 AuthProvider 내부에서만 사용할 수 있습니다.";
    const errorDetails = {
      message: errorMessage,
      stackTrace: new Error().stack,
      timestamp: new Date().toISOString(),
      componentTree: "컴포넌트가 AuthProvider 외부에서 렌더링되었습니다.",
    };
    
    console.error("[AuthContext] useAuth 호출 오류:", errorDetails);
    console.error("[AuthContext] 스택 트레이스:", new Error().stack);
    
    // 개발 환경에서만 상세 정보 표시
    if (import.meta.env.DEV) {
      console.group("🔴 useAuth 에러 상세 정보");
      console.error("에러 메시지:", errorMessage);
      console.error("발생 시간:", errorDetails.timestamp);
      console.error("스택 트레이스:", errorDetails.stackTrace);
      console.error("해결 방법:", "컴포넌트를 <AuthProvider>로 감싸주세요.");
      console.groupEnd();
    }
    
    throw new Error(errorMessage);
  }
  
  // 정상 호출 시 로그 (개발 환경에서만)
  if (import.meta.env.DEV) {
    console.log("[AuthContext] useAuth 정상 호출됨", {
      hasUser: !!context.user,
      timestamp: new Date().toISOString(),
    });
  }
  
  return context;
}

