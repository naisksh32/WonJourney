import { useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, MessageCircle } from "lucide-react";
import { Button } from "antd";
import ChatWindow from "@/features/chat/components/ChatWindow";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";

export default function ChatOverlay() {
  const { isPanelOpen, closePanel, buttonPosition } = useChatPanel();

  // ESC 키로 닫기
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isPanelOpen) {
        closePanel();
      }
    };

    if (isPanelOpen) {
      document.addEventListener("keydown", handleEscape);
      // 스크롤은 막지 않음 (다른 행동 가능하게)
    }

    return () => {
      document.removeEventListener("keydown", handleEscape);
    };
  }, [isPanelOpen, closePanel]);

  return (
    <AnimatePresence>
      {isPanelOpen && (
        <>
          {/* 채팅 패널 - 버튼 위치에 맞춰 표시 */}
          <motion.div
            initial={{ opacity: 0, scale: 0.5, y: 50 }}
            animate={{ 
              opacity: 1, 
              scale: 1, 
              y: 0,
              // 버튼 위치에 따라 채팅 패널 위치 결정
              ...(buttonPosition === 'right' 
                ? { right: 24, left: 'auto' } // right-6
                : { left: 24, right: 'auto' } // left-6
              ),
            }}
            exit={{ opacity: 0, scale: 0.5, y: 50 }}
            transition={{ duration: 0.25, type: "spring", stiffness: 300, damping: 30 }}
            className="fixed bottom-20 w-[380px] h-[576px] max-h-[85vh] rounded-lg shadow-[var(--shadow-card)] flex flex-col overflow-hidden border border-[var(--border)] bg-surface"
            style={{
              zIndex: 99999, // 최상위로 설정
            }}
            onClick={(e) => e.stopPropagation()}
          >
            {/* 헤더 */}
            <div 
              className="flex items-center gap-3 p-4 bg-surface border-b border-[var(--border)]"
            >
              {/* 아바타 */}
              <div className="h-10 w-10 rounded-full bg-[var(--brand-main)] flex items-center justify-center flex-shrink-0">
                <MessageCircle className="h-6 w-6 text-[var(--brand-main-foreground)]" />
              </div>
              
              {/* 이름과 상태 */}
              <div className="flex-1 min-w-0">
                <h2 className="text-base font-semibold text-foreground">AI 챗봇</h2>
                <p className="text-xs text-muted-foreground truncate">온라인</p>
              </div>
              
              {/* 닫기 버튼 */}
              <Button
                type="text"
                icon={<X className="h-5 w-5 text-foreground" />}
                onClick={closePanel}
                className="h-8 w-8 text-foreground hover:bg-muted flex items-center justify-center"
              />
            </div>

            {/* 채팅 영역 */}
            <div className="flex-1 overflow-hidden">
              <ChatWindow />
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

