import React from "react";
import { Card, Avatar, Typography, Space, Skeleton } from "antd";
import { UserOutlined, RobotOutlined } from "@ant-design/icons";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";

const { Text } = Typography;

// 인터페이스 수정 (useAIChat의 데이터 구조와 일치시키기)
interface MessageBubbleProps {
  msg: {
    role: string;     // sender -> role 변경
    content: string;  // text -> content 변경
    createdAt?: string;
  };
  currentUser?: {
    username: string;
  };
  loading?: boolean;  // 로딩 상태 추가
}

export default function MessageBubble({ msg, currentUser, loading = false }: MessageBubbleProps) {
  // role이 'user'인지 확인
  const isMyMessage = msg.role === "user";

  // 시간 포맷팅
  const formatTime = (dateString?: string) => {
    if (!dateString) return "";
    const date = new Date(dateString);
    return date.toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
  };

  // 마크다운 렌더링 컴포넌트
  const MarkdownContent = ({ content }: { content: string }) => (
    <div className="prose prose-sm max-w-none">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw]}
        components={{
          // 링크: 새 탭에서 열기 + 클릭 가능하게
          a: ({ node, href, children, ...props }) => {
            if (href && (href.startsWith('http://') || href.startsWith('https://'))) {
              return (
                <a
                  href={href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-[var(--wj-blue)] underline hover:text-[var(--brand-sub2)] visited:text-[var(--wj-purple)] cursor-pointer font-medium break-words"
                  style={{ 
                    wordBreak: 'break-all',
                    textDecoration: 'underline',
                  }}
                  {...props}
                >
                  {children}
                </a>
              );
            }
            return <span {...props}>{children}</span>;
          },
          // 줄바꿈 유지
          p: ({ node, children, ...props }) => (
            <p className="mb-2 last:mb-0 text-foreground" {...props}>
              {children}
            </p>
          ),
          // 헤더 스타일
          h2: ({ node, children, ...props }) => (
            <h2 className="text-lg font-bold mt-4 mb-2 text-foreground" {...props}>
              {children}
            </h2>
          ),
          h3: ({ node, children, ...props }) => (
            <h3 className="text-base font-semibold mt-3 mb-2 text-foreground" {...props}>
              {children}
            </h3>
          ),
          // 리스트 스타일
          ul: ({ node, children, ...props }) => (
            <ul className="list-disc list-inside mb-2 space-y-1 text-foreground" {...props}>
              {children}
            </ul>
          ),
          li: ({ node, children, ...props }) => (
            <li className="ml-2 text-foreground" {...props}>
              {children}
            </li>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );

  // CSS 변수에서 색상 가져오기
  const getCSSVariable = (varName: string, fallback: string): string => {
    if (typeof window !== 'undefined') {
      const value = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
      return value || fallback;
    }
    return fallback;
  };

  const bubbleBgColor = isMyMessage 
    ? getCSSVariable('--wj-pastel-blue', '#e6f7ff')
    : getCSSVariable('--wj-gray-200', '#f0f0f0');
  const bubbleBorderColor = isMyMessage 
    ? getCSSVariable('--wj-blue', '#91d5ff')
    : getCSSVariable('--wj-gray-300', '#d9d9d9');

  return (
    <div className={`flex w-full mb-3 ${isMyMessage ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[75%] relative ${isMyMessage ? "pr-2" : "pl-2"}`}>
        {/* 말풍선 꼬리 */}
        {isMyMessage ? (
          <div
            className="absolute"
            style={{
              right: "-8px",
              top: "20px",
              width: 0,
              height: 0,
              borderTop: "8px solid transparent",
              borderBottom: "8px solid transparent",
              borderLeft: `8px solid ${bubbleBgColor}`,
              zIndex: 1,
            }}
          />
        ) : (
          <div
            className="absolute"
            style={{
              left: "-8px",
              top: "20px",
              width: 0,
              height: 0,
              borderTop: "8px solid transparent",
              borderBottom: "8px solid transparent",
              borderRight: `8px solid ${bubbleBgColor}`,
              zIndex: 1,
            }}
          />
        )}
        
        <Card
          size="small"
          style={{
            backgroundColor: bubbleBgColor,
            border: `1px solid ${bubbleBorderColor}`,
            borderRadius: "12px",
            ...(isMyMessage 
              ? { borderTopRightRadius: "4px" }
              : { borderTopLeftRadius: "4px" }
            ),
            boxShadow: "0 1px 2px rgba(0,0,0,0.1)",
          }}
          styles={{
            body: {
              padding: "12px 16px",
            },
          }}
        >
          <Space size="small" orientation="vertical" style={{ width: "100%" }}>
            {/* 헤더: 아바타 + 이름 + 시간 */}
            <Space size="small" style={{ width: "100%", justifyContent: isMyMessage ? "flex-end" : "flex-start" }}>
              {!isMyMessage && (
                <Avatar
                  size="small"
                  icon={<RobotOutlined />}
                  style={{
                    backgroundColor: "var(--brand-main)",
                  }}
                />
              )}
              <div style={{ display: "flex", flexDirection: "column", alignItems: isMyMessage ? "flex-end" : "flex-start" }}>
                <Text strong style={{ fontSize: "12px", color: "var(--foreground)" }}>
                  {isMyMessage ? "나" : "AI 챗봇"}
                </Text>
                {msg.createdAt && (
                  <Text type="secondary" style={{ fontSize: "10px", color: "var(--muted-foreground)" }}>
                    {formatTime(msg.createdAt)}
                  </Text>
                )}
              </div>
              {isMyMessage && (
                <Avatar
                  size="small"
                  icon={<UserOutlined />}
                  style={{
                    backgroundColor: "var(--brand-main)",
                  }}
                />
              )}
            </Space>
            
            {/* 메시지 내용 */}
            <div style={{ marginTop: "4px" }}>
              {loading ? (
                // 로딩 중일 때 스켈레톤 표시
                <Skeleton
                  active
                  paragraph={{ rows: 2, width: ["100%", "80%"] }}
                  title={false}
                />
              ) : isMyMessage ? (
                // 사용자 메시지는 단순 텍스트
                <div className="whitespace-pre-wrap text-foreground" style={{ fontSize: "14px" }}>
                  {msg.content}
                </div>
              ) : (
                // AI 메시지는 마크다운 렌더링
                <MarkdownContent content={msg.content} />
              )}
            </div>
          </Space>
        </Card>
      </div>
    </div>
  );
}