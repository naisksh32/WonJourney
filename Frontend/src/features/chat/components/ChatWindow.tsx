import { useEffect, useRef, useState } from "react";
import InputBox from "@/features/chat/components/InputBox";
import MessageBubble from "@/features/chat/components/MessageBubble";
import { useAIChat } from "@/features/chat/hooks/useAIChat";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";

export default function ChatWindow() {
  const { messages, sendMessage, loading } = useAIChat();
  const { prefillMessage, clearPrefill } = useChatPanel();

  const inputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [draft, setDraft] = useState("");

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (!prefillMessage) return;
    setDraft(prefillMessage);
    inputRef.current?.focus();
    clearPrefill();
  }, [prefillMessage, clearPrefill]);

  return (
    <div className="flex flex-col h-full bg-surface">
      {/* 메시지 리스트 */}
      <div className="flex-1 overflow-y-auto px-4 py-2 space-y-1 bg-surface">
        {messages.length === 0 && !loading && (
          <div className="flex items-center justify-center h-full">
            <div className="text-center text-muted-foreground">
              <p className="text-sm">메시지를 입력해주세요</p>
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <MessageBubble key={i} msg={m} currentUser={{ username: "user" }} />
        ))}
        
        {/* 로딩 중 스켈레톤 - AI 메시지 버블 형태로 표시 */}
        {loading && (
          <MessageBubble
            msg={{
              role: "assistant",
              content: "",
              createdAt: new Date().toISOString(),
            }}
            currentUser={{ username: "user" }}
            loading={true}
          />
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* 입력창 */}
      <div className="p-3 bg-surface border-t border-[var(--border)]">
        <InputBox
          value={draft}
          onChange={setDraft}
          onSend={sendMessage}
          disabled={loading}
          inputRef={inputRef}
        />
      </div>
    </div>
  );
}
