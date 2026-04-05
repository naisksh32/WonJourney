import { useCallback, useEffect, useRef, useState } from "react";

type SelectionState = {
  text: string;
  x: number;
  y: number;
};

export interface SelectableArticleProps {
  content: string;
  onAskToChat: (text: string) => void;
}

const BUTTON_OFFSET_Y = 40;
const BUTTON_MAX_WIDTH = 170;

function useIsTouchPointer() {
  const [isTouch, setIsTouch] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const media = window.matchMedia?.("(pointer: coarse)");
    setIsTouch(media?.matches ?? false);

    const listener = (event: MediaQueryListEvent) => setIsTouch(event.matches);
    media?.addEventListener("change", listener);

    return () => media?.removeEventListener("change", listener);
  }, []);

  return isTouch;
}

export default function SelectableArticle({
  content,
  onAskToChat,
}: SelectableArticleProps) {
  const wrapperRef = useRef<HTMLDivElement>(null);
  const [selectionState, setSelectionState] = useState<SelectionState | null>(
    null,
  );
  const isTouchPointer = useIsTouchPointer();

  const clearSelection = useCallback(() => {
    setSelectionState(null);
  }, []);

  const readSelection = useCallback(() => {
    if (isTouchPointer) return; // 모바일은 추후 지원 예정
    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0) {
      clearSelection();
      return;
    }

    const selectedText = selection.toString();
    if (!selectedText || !selectedText.trim()) {
      clearSelection();
      return;
    }

    const range = selection.getRangeAt(0);
    const container = wrapperRef.current;
    if (!container) return;

    const commonAncestor = range.commonAncestorContainer;
    if (!container.contains(commonAncestor)) {
      clearSelection();
      return;
    }

    const rect = range.getBoundingClientRect();
    if (!rect || (rect.width === 0 && rect.height === 0)) {
      clearSelection();
      return;
    }

    const containerRect = container.getBoundingClientRect();
    // Scroll offset을 포함해 절대 좌표를 구한 뒤, wrapper 기준 좌표로 변환
    const scrollX = window.scrollX || window.pageXOffset;
    const scrollY = window.scrollY || window.pageYOffset;
    const absoluteLeft = rect.left + scrollX;
    const absoluteTop = rect.top + scrollY;
    const containerAbsoluteLeft = containerRect.left + scrollX;
    const containerAbsoluteTop = containerRect.top + scrollY;

    const relativeX = absoluteLeft - containerAbsoluteLeft;
    const relativeY = absoluteTop - containerAbsoluteTop;
    const maxX = Math.max(container.clientWidth - BUTTON_MAX_WIDTH, 0);

    setSelectionState({
      text: selectedText.trim(),
      x: Math.min(Math.max(relativeX, 0), maxX),
      y: Math.max(relativeY - BUTTON_OFFSET_Y, 0),
    });
  }, [clearSelection, isTouchPointer]);

  useEffect(() => {
    const handleMouseUp = () => {
      // 마우스를 뗄 때만 선택을 읽고 버튼을 표시
      readSelection();
    };
    const handleScroll = () => clearSelection();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        window.getSelection()?.removeAllRanges();
        clearSelection();
      }
    };
    const handleMouseDown = (event: MouseEvent) => {
      const target = event.target as Node;
      const button = wrapperRef.current?.querySelector(
        "[data-ask-chat-btn]",
      );
      if (button?.contains(target)) return;
      // 드래그 시작 시 버튼 숨기기
      clearSelection();
    };

    document.addEventListener("mouseup", handleMouseUp);
    window.addEventListener("scroll", handleScroll, { passive: true });
    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("mousedown", handleMouseDown);

    return () => {
      document.removeEventListener("mouseup", handleMouseUp);
      window.removeEventListener("scroll", handleScroll);
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("mousedown", handleMouseDown);
    };
  }, [clearSelection, readSelection]);

  useEffect(() => {
    const articleEl = wrapperRef.current;
    if (!articleEl) return;
    const handleArticleScroll = () => clearSelection();
    articleEl.addEventListener("scroll", handleArticleScroll, {
      passive: true,
    });
    return () => articleEl.removeEventListener("scroll", handleArticleScroll);
  }, [clearSelection]);

  const handleAskButtonClick = () => {
    if (!selectionState) return;
    onAskToChat(selectionState.text);
    clearSelection();
    window.getSelection()?.removeAllRanges();
  };

  return (
    <div ref={wrapperRef} className="relative">
      <div dangerouslySetInnerHTML={{ __html: content }} />
      {selectionState && (
        <button
          type="button"
          data-ask-chat-btn
          onClick={handleAskButtonClick}
          className="absolute z-10 px-3 py-1.5 text-xs font-medium text-white bg-[#111827] rounded-full shadow-lg cursor-pointer"
          style={{
            left: selectionState.x,
            top: selectionState.y,
          }}
        >
          챗봇에게 물어보기
        </button>
      )}
    </div>
  );
}
