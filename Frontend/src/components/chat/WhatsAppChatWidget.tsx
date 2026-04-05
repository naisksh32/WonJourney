import { FloatingWhatsApp } from "react-floating-whatsapp";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";
import { useEffect } from "react";

export default function WhatsAppChatWidget() {
  const { isPanelOpen, openPanel, closePanel } = useChatPanel();

  // FloatingWhatsApp의 내부 상태와 동기화
  useEffect(() => {
    // 위젯이 열릴 때 패널도 열기
    if (isPanelOpen) {
      // FloatingWhatsApp은 자체적으로 상태를 관리하므로
      // 여기서는 단순히 표시만 합니다
    }
  }, [isPanelOpen]);

  return (
    <FloatingWhatsApp
      phoneNumber="821012345678" // 예시 번호 (국제 형식)
      accountName="AI 챗봇"
      statusMessage="보통 1시간 이내에 답변합니다"
      chatMessage="안녕하세요! 무엇을 도와드릴까요? 😊"
      placeholder="메시지를 입력하세요..."
      darkMode={false}
      allowClickAway={true}
      allowEsc={true}
      notification={true}
      notificationDelay={60}
      notificationSound={false}
      // 커스텀 스타일 (선택사항)
      styles={{
        zIndex: 50,
      }}
    />
  );
}

