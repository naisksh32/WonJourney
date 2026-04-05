import ChatWindow from "@/features/chat/components/ChatWindow";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";

export default function SidebarDetail() {
  const { isPanelOpen } = useChatPanel();

  return (
    <div
      className={`transition-all duration-300 shadow overflow-hidden border-l border-border bg-card text-card-foreground ${
        isPanelOpen ? "w-96" : "w-0"
      }`}
    >
      <div className="w-96 h-full flex flex-col">
        {/* 헤더 */}
        <div className="flex items-center justify-between p-4 border-b border-border bg-card text-card-foreground">
          <h2 className="text-lg font-bold">AI 챗봇</h2>
        </div>

        {/* AI 챗봇 영역 */}
        <div className="flex-1 overflow-hidden p-3 bg-background text-foreground">
          <ChatWindow />
        </div>
      </div>
    </div>
  );
}
