import { MessageCircle, X } from "lucide-react";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";
import { useRef, useState, useEffect } from "react";

export default function FloatingChatButton() {
  const { isPanelOpen, togglePanel, buttonPosition, setButtonPosition } = useChatPanel();
  const buttonRef = useRef<HTMLButtonElement | null>(null);
  const [windowWidth, setWindowWidth] = useState(() => 
    typeof window !== 'undefined' ? window.innerWidth : 1920
  );
  const [dragging, setDragging] = useState(false);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [dragStartPos, setDragStartPos] = useState({ x: 0, y: 0 });

  // 화면 크기 변경 감지
  useEffect(() => {
    const handleResize = () => {
      setWindowWidth(window.innerWidth);
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // 버튼 위치 계산
  const buttonX = buttonPosition === 'right' 
    ? windowWidth - 64 - 24  // right-6 = 24px, 버튼 크기 64px
    : 24; // left-6 = 24px
  const buttonY = typeof window !== 'undefined' ? window.innerHeight - 64 - 24 : 100; // bottom-6 = 24px

  const [pos, setPos] = useState({ x: buttonX, y: buttonY });

  // buttonPosition이 변경되면 위치 업데이트
  useEffect(() => {
    if (!dragging) {
      setPos({ x: buttonX, y: buttonY });
    }
  }, [buttonPosition, windowWidth, buttonX, buttonY, dragging]);

  const handleMouseDown = (e: React.MouseEvent) => {
    e.preventDefault();
    setDragging(true);
    const rect = buttonRef.current?.getBoundingClientRect();
    if (rect) {
      setOffset({
        x: e.clientX - rect.left,
        y: e.clientY - rect.top,
      });
      setDragStartPos({
        x: e.clientX,
        y: e.clientY,
      });
    }
  };

  const handleMouseMove = (e: MouseEvent) => {
    if (!dragging) return;
    setPos({
      x: e.clientX - offset.x,
      y: e.clientY - offset.y,
    });
  };

  const handleMouseUp = (e: MouseEvent) => {
    if (!dragging) return;
    
    const dragDistance = Math.sqrt(
      Math.pow(e.clientX - dragStartPos.x, 2) + 
      Math.pow(e.clientY - dragStartPos.y, 2)
    );

    // 드래그가 거의 없으면 클릭으로 간주
    if (dragDistance < 5) {
      togglePanel();
      setDragging(false);
      return;
    }

    // 드래그 종료 시점의 마우스 커서 X 위치를 기준으로 판단
    const screenCenter = windowWidth / 2;
    if (e.clientX < screenCenter) {
      setButtonPosition('left');
    } else {
      setButtonPosition('right');
    }

    setDragging(false);
  };

  useEffect(() => {
    if (dragging) {
      window.addEventListener("mousemove", handleMouseMove);
      window.addEventListener("mouseup", handleMouseUp);
    }
    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
    };
  }, [dragging, offset, dragStartPos, windowWidth]);

  return (
    <button
      ref={buttonRef}
      data-floating-chat-button
      onMouseDown={handleMouseDown}
      className="fixed z-50 h-16 w-16 rounded-full shadow-[0_6px_20px_rgba(0,0,0,0.06)] flex items-center justify-center text-white cursor-grab active:cursor-grabbing select-none border border-[rgba(0,0,0,0.115)]"
      style={{
        backgroundColor: isPanelOpen ? 'var(--destructive)' : 'var(--brand-main)',
        left: pos.x,
        top: pos.y,
        zIndex: 99999, // 최상위로 설정
        transform: dragging ? 'scale(1.05)' : 'scale(1)',
        transition: dragging ? 'none' : 'left 0.3s ease-out, top 0.3s ease-out, transform 0.2s ease, background-color 0.2s ease',
      }}
    >
      <div
        style={{
          transform: `rotate(${isPanelOpen ? 90 : 0}deg)`,
          transition: 'transform 0.2s ease',
        }}
      >
        {isPanelOpen ? (
          <X className="h-7 w-7 text-white" />
        ) : (
          <MessageCircle className="h-7 w-7 text-white" />
        )}
      </div>
    </button>
  );
}
