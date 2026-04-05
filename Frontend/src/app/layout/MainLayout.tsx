import { Outlet, useSearchParams } from "react-router-dom";
import Navbar from "@/app/layout/Navbar";
import { ChatProvider } from "@/features/chat/contexts/ChatContext";
import { PortfolioProvider } from "@/features/portfolio/contexts/PortfolioContext";
import { NewsProvider } from "@/features/news/contexts/NewsContext";
import FloatingChatButton from "@/components/chat/FloatingChatButton";
import ChatOverlay from "@/components/chat/ChatOverlay";
import AntdProvider from "@/providers/AntdProvider";

export default function MainLayout() {
  const [searchParams] = useSearchParams();
  const isShareMode = searchParams.get('share') === 'true'; // 공유 모드 감지

  // 공유 모드일 때는 헤더와 사이드바 없이 콘텐츠만 표시
  if (isShareMode) {
    return (
      <NewsProvider>
        <PortfolioProvider>
          <div className="min-h-screen bg-background text-foreground">
            <main className="w-full">
              <Outlet />
            </main>
          </div>
        </PortfolioProvider>
      </NewsProvider>
    );
  }

  // 일반 모드: 헤더와 사이드바 포함
  return (
    <AntdProvider>
      <NewsProvider>
        <ChatProvider>
          <PortfolioProvider>
            <div className="relative flex h-screen w-screen overflow-hidden bg-background text-foreground">
          {/* 🔵 상단 네비게이션 */}
          <div className="fixed top-0 left-0 w-full z-30">
            <Navbar />
          </div>

          {/* 🟩 본문 전체 */}
          <div className="flex flex-1 pt-16 overflow-hidden bg-background text-foreground">
            {/* 🟢 메인 콘텐츠 */}
            <main className="flex-1 min-w-0 overflow-y-auto bg-background text-foreground">
              <Outlet />
            </main>
          </div>

          {/* 플로팅 채팅 버튼 */}
          <FloatingChatButton />

          {/* 채팅 오버레이 */}
          <ChatOverlay />
        </div>
          </PortfolioProvider>
        </ChatProvider>
      </NewsProvider>
    </AntdProvider>
  );
}
