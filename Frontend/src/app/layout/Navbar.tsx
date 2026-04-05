import { NavLink, useNavigate, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  Newspaper,
  GraduationCap,
  ChevronDown,
  LineChart,
  FileText,
  User,
  LogOut,
  Moon,
  Sun,
  Shield,
} from "lucide-react";
import { useState, useRef, useEffect } from "react";
import { Button } from "antd";
import { LoginModal, useAuth } from "@/features/auth";

export default function Navbar() {
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [isDark, setIsDark] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const userMenuTimeout = useRef<NodeJS.Timeout | null>(null);

  // AuthContext에서 user 상태 가져오기
  const { user, logout: authLogout } = useAuth();

  // 다크모드 초기화
  useEffect(() => {
    const saved = localStorage.getItem("theme");
    if (saved === "dark") {
      setIsDark(true);
      document.documentElement.classList.add("dark");
    } else {
      setIsDark(false);
      document.documentElement.classList.remove("dark");
    }
  }, []);

  // 다크모드 토글
  const toggleDarkMode = () => {
    const next = !isDark;
    setIsDark(next);

    if (next) {
      document.documentElement.classList.add("dark");
      localStorage.setItem("theme", "dark");
    } else {
      document.documentElement.classList.remove("dark");
      localStorage.setItem("theme", "light");
    }
  };

  const isPortfolioActive =
    location.pathname === "/app/portfolio" || location.pathname.startsWith("/app/portfolio");

  const handleUserMenuEnter = () => {
    if (userMenuTimeout.current) clearTimeout(userMenuTimeout.current);
    setUserMenuOpen(true);
  };

  const handleUserMenuLeave = () => {
    userMenuTimeout.current = setTimeout(() => setUserMenuOpen(false), 300);
  };

  const handleLogout = async () => {
    try {
      const sessionId = localStorage.getItem("session_id");
      
      if (sessionId) {
        // 백엔드 로그아웃 API 호출
        await fetch("http://localhost:8000/api/v1/auth/logout", {
          method: "POST",
          headers: {
            "Session-Id": sessionId,
          },
          credentials: "include", // 쿠키 포함
        });
      }
    } catch (error) {
      console.error("로그아웃 오류:", error);
    } finally {
      // AuthContext를 통해 상태 업데이트
      authLogout();
      navigate("/", { replace: true });
    }
  };

  return (
    <nav className="bg-card border-b border-border text-card-foreground backdrop-blur-lg relative z-50 h-16 flex items-center justify-between px-8">
      {/* 로고 */}
      <div
        className="flex items-center gap-3 cursor-pointer select-none"
        onClick={() => navigate(user ? "/app/home" : "/")}
      >
        <div className="w-10 h-10 rounded-xl flex items-center justify-center overflow-hidden">
          <img 
            src="/logo.png" 
            alt="WONJourney Logo" 
            className="w-full h-full object-contain"
          />
        </div>
        <h2 className="text-[var(--brand-main)] font-semibold">WONJourney</h2>
      </div>

      {/* 메뉴 */}
      <div className="flex items-center gap-4">
        {/* 로그인/사용자 메뉴 */}
        {user ? (
          <>
            {/* 뉴스 */}
            <NavLink to="/app/news">
              {({ isActive }) => (
                <Button
                  type={isActive ? "primary" : "text"}
                  className={`rounded-full flex items-center gap-2 ${
                    isActive
                      ? "bg-[var(--brand-main)] text-[var(--brand-main-foreground)]"
                      : "text-foreground hover:bg-accent hover:text-accent-foreground"
                  }`}
                >
                  <Newspaper className="h-4 w-4" />
                  뉴스
                </Button>
              )}
            </NavLink>

            {/* 학습 */}
            <NavLink to="/app/learning">
              {({ isActive }) => (
                <Button
                  type={isActive ? "primary" : "text"}
                  className={`rounded-full flex items-center gap-2 ${
                    isActive
                      ? "bg-[var(--brand-main)] text-[var(--brand-main-foreground)]"
                      : "text-foreground hover:bg-accent hover:text-accent-foreground"
                  }`}
                >
                  <GraduationCap className="h-4 w-4" />
                  학습
                </Button>
              )}
            </NavLink>

            {/* 시장 */}
            <NavLink to="/app/market">
              {({ isActive }) => (
                <Button
                  type={isActive ? "primary" : "text"}
                  className={`rounded-full flex items-center gap-2 ${
                    isActive
                      ? "bg-primary text-primary-foreground hover:bg-brand-sub2"
                      : "text-foreground hover:bg-accent hover:text-accent-foreground"
                  }`}
                >
                  <LineChart className="h-4 w-4" />
                  시장
                </Button>
              )}
            </NavLink>

            {/* 재무제표 */}
            <NavLink to="/app/fs">
              {({ isActive }) => (
                <Button
                  type={isActive ? "primary" : "text"}
                  className={`rounded-full flex items-center gap-2 ${
                    isActive
                      ? "bg-[var(--brand-main)] text-[var(--brand-main-foreground)]"
                      : "text-foreground hover:bg-accent hover:text-accent-foreground"
                  }`}
                >
                  <FileText className="h-4 w-4" />
                  재무제표
                </Button>
              )}
            </NavLink>

                    {/* 포트폴리오 */}
                    <NavLink to="/app/portfolio">
                      {({ isActive }) => (
                        <Button
                          type={isActive ? "primary" : "text"}
                          className={`rounded-full flex items-center gap-2 ${
                            isActive
                              ? "bg-[var(--brand-main)] text-[var(--brand-main-foreground)]"
                              : "text-foreground"
                          }`}
                        >
                          <LayoutDashboard className="h-4 w-4" />
                          포트폴리오
                        </Button>
                      )}
                    </NavLink>

                    {/* Ant Design 예제 (임시, 개발용) */}
                    <NavLink to="/app/examples">
                      {({ isActive }) => (
                        <Button
                          type={isActive ? "primary" : "text"}
                          className={`rounded-full flex items-center gap-2 ${
                            isActive
                              ? "bg-[var(--brand-main)] text-[var(--brand-main-foreground)]"
                              : "text-foreground hover:bg-accent hover:text-accent-foreground"
                          }`}
                        >
                          예제
                        </Button>
                      )}
                    </NavLink>

                    {/* 관리자 (임시) */}
                    <NavLink to="/app/admin">
                      {({ isActive }) => (
                        <Button
                          type={isActive ? "primary" : "text"}
                          className={`rounded-full flex items-center gap-2 ${
                            isActive
                              ? "bg-[var(--brand-main)] text-[var(--brand-main-foreground)]"
                              : "text-foreground hover:bg-accent hover:text-accent-foreground"
                          }`}
                        >
                          <Shield className="h-4 w-4" />
                          관리자
                        </Button>
                      )}
                    </NavLink>
                  </>
                ) : null}
        {user ? (
          <div
            className="relative"
            onMouseEnter={handleUserMenuEnter}
            onMouseLeave={handleUserMenuLeave}
          >
            <Button
              type="text"
              className="rounded-full flex items-center gap-2 hover:bg-accent hover:text-accent-foreground"
            >
              <div className="w-8 h-8 rounded-full bg-[var(--brand-main)] flex items-center justify-center">
                <User className="h-4 w-4 text-[var(--brand-main-foreground)]" />
              </div>
              <span className="text-sm font-medium text-foreground">{user.nickname}</span>
              <ChevronDown
                className={`h-4 w-4 transition-transform duration-200 text-foreground ${
                  userMenuOpen ? "rotate-180" : ""
                }`}
              />
            </Button>

            {userMenuOpen && (
              <div className="absolute right-0 mt-2 w-48 border border-border rounded-lg shadow-lg text-card-foreground animate-fade-in bg-card dark:bg-surface-elevated">
                <div className="px-4 py-3 border-b border-border">
                  <p className="text-sm font-semibold text-foreground">
                    {user.nickname}
                  </p>
                </div>
                <button
                  onClick={handleLogout}
                  className="w-full px-4 py-2 text-sm text-left cursor-pointer hover:bg-accent flex items-center gap-2 text-foreground"
                >
                  <LogOut className="h-4 w-4" />
                  로그아웃
                </button>
              </div>
            )}
          </div>
        ) : (
          <Button
            onClick={() => setIsLoginModalOpen(true)}
            type="primary"
            className="rounded-full"
          >
            로그인
          </Button>
        )}

        {/* 다크모드 토글 버튼 */}
        <Button
          type="text"
          onClick={toggleDarkMode}
          className="rounded-full flex items-center justify-center hover:bg-accent hover:text-accent-foreground"
          title={isDark ? "라이트 모드로 전환" : "다크 모드로 전환"}
        >
          {isDark ? (
            <Sun className="h-5 w-5 text-foreground" />
          ) : (
            <Moon className="h-5 w-5 text-foreground" />
          )}
        </Button>
      </div>

      {/* 로그인 모달 */}
      <LoginModal
        isOpen={isLoginModalOpen}
        onClose={() => setIsLoginModalOpen(false)}
      />
    </nav>
  );
}
