import axios from "axios";

const AI_API_URL = import.meta.env.VITE_MCP_API_URL || "http://localhost:8000";

// 1. [NEW] 메시지 타입 정의 (백엔드와 통일)
export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
}

// 2. [NEW] 응답 타입 정의
export interface ChatResponse {
  reply: string;
}

/**
 * 챗봇 대화 요청 함수
 * (전체 대화 기록을 백엔드로 전송)
 */
export async function sendChatToAI(messages: ChatMessage[], temperature: number = 0.7): Promise<string> {
  try {
    // ✅ [수정] 주소 변경: /api/v1/chat -> /api/v1/chat/message (백엔드 라우터 참고)
    // ✅ [수정] 데이터 구조 변경: { messages, temperature }
    const res = await axios.post<ChatResponse>(
      `${AI_API_URL}/api/v1/chat/message`,
      {
        messages: messages,
        temperature: temperature
      },
      { timeout: 120000 } // LLM은 느리므로 60초(넉넉히)
    );

    // ✅ [수정] 응답에서 reply만 추출
    return res.data.reply;

  } catch (error: any) {
    console.error("❌ AI 서버 요청 실패:", error);

    if (error.code === "ECONNREFUSED" || error.message.includes("Network Error"))
      throw new Error("⚠️ 서버에 연결할 수 없습니다.");
    if (error.code === "ECONNABORTED" || error.message.includes("timeout"))
      throw new Error("⏰ 답변 생성이 지연되고 있습니다.");

    if (error.response) {
      const status = error.response.status;
      // 에러 메시지가 백엔드에서 오면 그걸 보여줌
      const serverMsg = error.response.data?.detail || "서버 오류가 발생했습니다.";

      if (status >= 500) throw new Error(`💥 ${serverMsg}`);
      if (status === 404) throw new Error("🚫 API 엔드포인트를 찾을 수 없습니다.");
      if (status === 400) throw new Error("❗ 요청 형식이 올바르지 않습니다.");
    }

    throw new Error("⚠️ 알 수 없는 오류가 발생했습니다.");
  }
}