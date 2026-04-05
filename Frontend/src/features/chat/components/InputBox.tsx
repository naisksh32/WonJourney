import { useEffect } from "react";

interface InputBoxProps {
  value: string;
  onChange: (value: string) => void;
  onSend: (text: string) => void;
  disabled: boolean;
  inputRef: React.RefObject<HTMLInputElement>;
}

export default function InputBox({
  value,
  onChange,
  onSend,
  disabled,
  inputRef,
}: InputBoxProps) {
  const handleSend = () => {
    if (!value.trim()) return;
    onSend(value);
    onChange("");
    setTimeout(() => inputRef?.current?.focus(), 50);
  };

  useEffect(() => {
    if (!disabled) inputRef?.current?.focus();
  }, [disabled, inputRef]);

  return (
    <div className="flex items-center gap-2 bg-input rounded-lg px-3 py-2 border border-[var(--border)]">
      {/* 입력창 */}
      <input
        ref={inputRef}
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && handleSend()}
        placeholder={disabled ? "🤖 답변 생성 중..." : "메시지 입력..."}
        className={`
          flex-1 bg-transparent outline-none text-sm
          ${disabled 
            ? "text-muted-foreground cursor-not-allowed"
            : "text-foreground"
          }
        `}
        readOnly={disabled}
      />

      {/* 전송 버튼 */}
      <button
        onClick={handleSend}
        disabled={disabled}
        className={`
          p-2 rounded-full transition-all
          ${disabled
            ? "text-muted-foreground cursor-not-allowed"
            : "text-[var(--brand-main)] hover:bg-[var(--brand-main)]/10 active:scale-95"
          }
        `}
      >
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path
            d="M22 2L11 13"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M22 2L15 22L11 13L2 9L22 2Z"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>
    </div>
  );
}
