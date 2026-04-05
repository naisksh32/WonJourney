import { useState } from "react";
import { sendChatToAI, ChatMessage } from "@/features/chat/services/llmService";

// [수정] 화면 표시용 메시지 타입 (ChatMessage 확장)
export interface UIMessage extends ChatMessage {
  createdAt: string;
}

export function useAIChat() {
  // [수정] 상태 관리: 단순 텍스트가 아닌 구조화된 메시지 리스트
  const [messages, setMessages] = useState<UIMessage[]>([]);
  const [loading, setLoading] = useState(false);

  const sendMessage = async (text: string) => {
    if (!text.trim()) return;

    // 1. 사용자 메시지 생성 (화면용)
    const userMsg: UIMessage = {
      role: "user",
      content: text,
      createdAt: new Date().toISOString(),
    };

    // 2. 화면 즉시 업데이트 (낙관적 업데이트)
    // 기존 메시지들에 방금 입력한 메시지를 추가
    const currentHistory = [...messages, userMsg];
    setMessages(currentHistory);
    setLoading(true);

    try {
      // 3. 백엔드 요청 (전체 히스토리 전송)
      // createdAt 같은 UI용 속성은 제외하고 role, content만 보냅니다.
      const apiHistory = currentHistory.map(({ role, content }) => ({ role, content }));

      const aiReplyText = await sendChatToAI(apiHistory);
      console.log("AI 응답:", aiReplyText);

      // 4. AI 응답 메시지 추가
      const aiMsg: UIMessage = {
        role: "assistant",
        content: aiReplyText, // ◀◀◀ [수정] 감정 분석 결과 대신 실제 답변 텍스트 사용
        createdAt: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, aiMsg]);

    } catch (err: any) {
      const errorText = err.message || "⚠️ 대화 중 오류가 발생했습니다.";

      // 에러 메시지를 챗봇이 말한 것처럼 추가
      const errorMsg: UIMessage = {
        role: "assistant", // assistant 대신 system으로 해도 됨
        content: errorText,
        createdAt: new Date().toISOString()
      };

      setMessages((prev) => [...prev, errorMsg]);

    } finally {
      setLoading(false);
    }
  };

  // (선택) 대화 초기화 기능
  const clearChat = () => setMessages([]);

  return { messages, sendMessage, loading, clearChat };
}