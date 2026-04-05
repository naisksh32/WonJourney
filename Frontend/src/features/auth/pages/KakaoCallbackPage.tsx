import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";

export default function KakaoCallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  
  console.log("[KakaoCallbackPage] 컴포넌트 렌더링 시작");
  
  // useAuth를 안전하게 사용
  let loginFn: ((userData: any) => void) | null = null;
  try {
    console.log("[KakaoCallbackPage] useAuth 호출 시도...");
    const auth = useAuth();
    loginFn = auth.login;
    console.log("[KakaoCallbackPage] ✅ useAuth 정상 호출, login 함수 획득");
  } catch (error: any) {
    console.error("[KakaoCallbackPage] ❌ useAuth 호출 실패!");
    console.error("[KakaoCallbackPage] 에러 메시지:", error.message);
    console.error("[KakaoCallbackPage] 에러 스택:", error.stack);
    console.error("[KakaoCallbackPage] 발생 시간:", new Date().toISOString());
    console.error("[KakaoCallbackPage] 원인 분석:", {
      가능한_원인: "KakaoCallbackPage가 AuthProvider로 감싸져 있지 않음",
      해결방법: "라우터에서 KakaoCallbackPage를 <AuthProvider>로 감싸주세요",
    });
    setError("인증 시스템 오류가 발생했습니다. 잠시 후 다시 시도해주세요.");
  }

  useEffect(() => {
    // 이미 처리 중이면 중복 실행 방지
    if (isProcessing) return;

    const handleKakaoCallback = async () => {
      const code = searchParams.get("code");
      const errorParam = searchParams.get("error");

      // 에러 처리
      if (errorParam) {
        setError("로그인이 취소되었습니다.");
        setTimeout(() => navigate("/"), 2000);
        return;
      }

      // 인가 코드가 없는 경우
      if (!code) {
        setError("인가 코드가 없습니다.");
        setTimeout(() => navigate("/"), 2000);
        return;
      }

      // 이미 처리된 코드인지 확인 (sessionStorage 사용)
      const processedCode = sessionStorage.getItem("processed_kakao_code");
      if (processedCode === code) {
        console.log("이미 처리된 인가 코드입니다. 중복 실행 방지.");
        return;
      }

      // 처리 시작
      setIsProcessing(true);
      sessionStorage.setItem("processed_kakao_code", code);

      try {
        // 백엔드 API로 인가 코드 전송
        const response = await fetch("http://localhost:8000/api/v1/auth/kakao/callback", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          credentials: "include", // 쿠키 포함
          body: JSON.stringify({ code }),
        });

        if (!response.ok) {
          throw new Error("백엔드 로그인 처리 실패");
        }

        const result = await response.json();
        
        // 세션 ID 저장
        localStorage.setItem("session_id", result.data.session_id);
        console.log("[KakaoCallbackPage] 세션 ID 저장 완료:", result.data.session_id);
        
        // AuthContext를 통해 사용자 정보 업데이트
        if (loginFn) {
          console.log("[KakaoCallbackPage] AuthContext에 사용자 정보 업데이트 시도");
          loginFn(result.data.user);
          console.log("[KakaoCallbackPage] ✅ 사용자 정보 업데이트 완료:", result.data.user);
        } else {
          // login 함수가 없으면 localStorage에 직접 저장
          console.warn("[KakaoCallbackPage] ⚠️ login 함수 없음, localStorage에 직접 저장");
          localStorage.setItem("user_info", JSON.stringify(result.data.user));
        }

        // 처리 완료 후 sessionStorage 정리
        sessionStorage.removeItem("processed_kakao_code");

        // 최초 로그인 여부 확인 (관심 산업 선택 여부)
        try {
          const userInfoResponse = await fetch("http://localhost:8000/api/v1/users/me", {
            headers: {
              "Session-Id": result.data.session_id,
            },
          });
          
          if (userInfoResponse.ok) {
            const userInfo = await userInfoResponse.json();
            console.log("[KakaoCallback] 사용자 정보:", userInfo);
            // 관심 산업이 없으면 온보딩 페이지로 이동 (최초 회원가입)
            if (!userInfo.data.has_interests) {
              console.log("[KakaoCallbackPage] 관심 산업 없음, 온보딩 페이지로 이동");
              navigate("/app/onboarding", { replace: true });
              return;
            }
          }
        } catch (err) {
          console.error("[KakaoCallback] 사용자 정보 확인 실패:", err);
        }

        // 뉴스 페이지로 리다이렉트 (로그인 후 첫 화면)
        navigate("/app/news", { replace: true });
      } catch (err) {
        console.error("카카오 로그인 처리 중 오류:", err);
        setError("로그인 처리 중 오류가 발생했습니다.");
        setIsProcessing(false);
        
        // 에러 발생 시 sessionStorage 정리
        sessionStorage.removeItem("processed_kakao_code");
        
        setTimeout(() => navigate("/"), 2000);
      }
    };

    handleKakaoCallback();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  // 의도적으로 빈 배열 사용 - 컴포넌트 마운트 시 1회만 실행

  return (
    <div className="flex items-center justify-center min-h-screen bg-background">
      <div className="text-center">
        {error ? (
          <>
            <div className="text-[var(--status-danger)] mb-4">
              <svg
                className="w-16 h-16 mx-auto mb-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <p className="text-lg text-foreground">{error}</p>
            <p className="text-sm text-muted-foreground mt-2">
              잠시 후 메인 페이지로 이동합니다...
            </p>
          </>
        ) : (
          <>
            <div className="inline-block w-16 h-16 border-4 border-[var(--brand-main)] border-t-transparent rounded-full animate-spin mb-4"></div>
            <p className="text-lg text-foreground">로그인 처리 중...</p>
            <p className="text-sm text-muted-foreground mt-2">
              잠시만 기다려 주세요.
            </p>
          </>
        )}
      </div>
    </div>
  );
}

