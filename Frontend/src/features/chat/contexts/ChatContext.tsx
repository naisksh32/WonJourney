import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

interface ChatContextValue {
  isPanelOpen: boolean;
  openPanel: () => void;
  closePanel: () => void;
  togglePanel: () => void;
  askToChat: (text: string) => void;
  prefillMessage: string | null;
  clearPrefill: () => void;
  buttonPosition: 'left' | 'right';
  setButtonPosition: (position: 'left' | 'right') => void;
}

const ChatContext = createContext<ChatContextValue | undefined>(undefined);

export function ChatProvider({ children }: { children: ReactNode }) {
  const [isPanelOpen, setIsPanelOpen] = useState(false);
  const [prefillMessage, setPrefillMessage] = useState<string | null>(null);
  // 플로팅 버튼 위치: 'left' (왼쪽 하단) 또는 'right' (오른쪽 하단)
  const [buttonPosition, setButtonPosition] = useState<'left' | 'right'>(() => {
    // localStorage에서 저장된 위치 불러오기
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('chatButtonPosition');
      if (saved === 'left' || saved === 'right') {
        return saved;
      }
    }
    return 'right'; // 기본값: 오른쪽 하단
  });

  const openPanel = useCallback(() => setIsPanelOpen(true), []);
  const closePanel = useCallback(() => setIsPanelOpen(false), []);
  const togglePanel = useCallback(
    () => setIsPanelOpen((prev) => !prev),
    [],
  );

  const clearPrefill = useCallback(() => setPrefillMessage(null), []);

  const askToChat = useCallback((text: string) => {
    if (!text.trim()) return;
    setPrefillMessage(text.trim());
    setIsPanelOpen(true);
  }, []);

  const handleSetButtonPosition = useCallback((position: 'left' | 'right') => {
    setButtonPosition(position);
    // localStorage에 위치 저장
    if (typeof window !== 'undefined') {
      localStorage.setItem('chatButtonPosition', position);
    }
  }, []);

  const value = useMemo<ChatContextValue>(
    () => ({
      isPanelOpen,
      openPanel,
      closePanel,
      togglePanel,
      askToChat,
      prefillMessage,
      clearPrefill,
      buttonPosition,
      setButtonPosition: handleSetButtonPosition,
    }),
    [
      askToChat,
      clearPrefill,
      closePanel,
      isPanelOpen,
      openPanel,
      prefillMessage,
      togglePanel,
      buttonPosition,
      handleSetButtonPosition,
    ],
  );

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>;
}

export function useChatPanel() {
  const context = useContext(ChatContext);
  if (!context) {
    throw new Error("useChatPanel must be used within a ChatProvider");
  }

  return context;
}
