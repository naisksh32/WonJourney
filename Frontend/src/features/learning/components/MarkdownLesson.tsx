// src/features/learning/components/MarkdownLesson.tsx
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";
import { Button, Tooltip } from "antd";
import { UpOutlined, DownOutlined, VerticalAlignTopOutlined, VerticalAlignBottomOutlined, MenuOutlined } from "@ant-design/icons";

interface MarkdownLessonProps {
  /** public/contents/ 아래의 파일 이름 (확장자 제외) */
  slug: string; // 예: "learn_1-1"
  title?: string;
  description?: string;
  nextLessonId?: string | null;
  prevLessonId?: string | null;
  isLastLesson?: boolean;
}

export function MarkdownLesson({ 
  slug, 
  title, 
  description, 
  nextLessonId,
  prevLessonId,
  isLastLesson = false 
}: MarkdownLessonProps) {
  const navigate = useNavigate();
  const [content, setContent] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isButtonGroupOpen, setIsButtonGroupOpen] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(null);
    
    fetch(`/contents/${slug}.md`)
      .then((res) => {
        if (!res.ok) {
          throw new Error('파일을 불러올 수 없습니다.');
        }
        return res.text();
      })
      .then((text) => setContent(text))
      .catch((err) => {
        console.error('마크다운 로드 실패:', err);
        setError('학습 자료를 불러오는데 실패했습니다.');
      })
      .finally(() => setLoading(false));
  }, [slug]);

  // 스크롤 함수
  const getScrollContainer = () => {
    // MainLayout의 main 요소를 찾기
    const mainElement = document.querySelector('main.overflow-y-auto');
    if (mainElement) {
      return mainElement;
    }
    // fallback: window 스크롤
    return window;
  };

  const scrollUp = () => {
    const scrollContainer = getScrollContainer();
    const scrollAmount = window.innerHeight * 0.7;
    
    if (scrollContainer === window) {
      window.scrollBy({ top: -scrollAmount, behavior: 'smooth' });
    } else {
      (scrollContainer as HTMLElement).scrollBy({ top: -scrollAmount, behavior: 'smooth' });
    }
  };

  const scrollDown = () => {
    const scrollContainer = getScrollContainer();
    const scrollAmount = window.innerHeight * 0.7;
    
    if (scrollContainer === window) {
      window.scrollBy({ top: scrollAmount, behavior: 'smooth' });
    } else {
      (scrollContainer as HTMLElement).scrollBy({ top: scrollAmount, behavior: 'smooth' });
    }
  };

  const scrollToTop = () => {
    const scrollContainer = getScrollContainer();
    
    if (scrollContainer === window) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      (scrollContainer as HTMLElement).scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const scrollToBottom = () => {
    const scrollContainer = getScrollContainer();
    
    if (scrollContainer === window) {
      window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'smooth' });
    } else {
      const element = scrollContainer as HTMLElement;
      element.scrollTo({ top: element.scrollHeight, behavior: 'smooth' });
    }
  };

  return (
    <div className="relative">
      {/* 왼쪽 하단 플로팅 스크롤 버튼 그룹 (중앙 기준 위/아래 배치) */}
      <div 
        className="fixed left-6 bottom-6 z-50 flex flex-col items-center gap-2 group"
        onMouseEnter={() => setIsButtonGroupOpen(true)}
        onMouseLeave={() => setIsButtonGroupOpen(false)}
      >
        {/* 위쪽 버튼들 */}
        <div className={`flex flex-col gap-2 transition-all duration-200 ${isButtonGroupOpen ? 'opacity-100 translate-y-0 pointer-events-auto' : 'opacity-0 translate-y-2 pointer-events-none'}`}>
          <Tooltip title="맨 위로" placement="right" mouseEnterDelay={0}>
            <Button
              type="primary"
              shape="circle"
              icon={<VerticalAlignTopOutlined />}
              size="large"
              onClick={scrollToTop}
              className="shadow-lg"
            />
          </Tooltip>
          <Tooltip title="위로" placement="right" mouseEnterDelay={0}>
            <Button
              type="primary"
              shape="circle"
              icon={<UpOutlined />}
              size="large"
              onClick={scrollUp}
              className="shadow-lg"
            />
          </Tooltip>
        </div>

        {/* 중앙 메인 버튼 */}
        <Button
          type="primary"
          shape="circle"
          icon={<MenuOutlined />}
          size="large"
          className="shadow-lg"
          onClick={() => setIsButtonGroupOpen(!isButtonGroupOpen)}
          onMouseEnter={() => setIsButtonGroupOpen(true)}
        />

        {/* 아래쪽 버튼들 */}
        <div className={`flex flex-col gap-2 transition-all duration-200 ${isButtonGroupOpen ? 'opacity-100 translate-y-0 pointer-events-auto' : 'opacity-0 -translate-y-2 pointer-events-none'}`}>
          <Tooltip title="아래로" placement="right" mouseEnterDelay={0}>
            <Button
              type="primary"
              shape="circle"
              icon={<DownOutlined />}
              size="large"
              onClick={scrollDown}
              className="shadow-lg"
            />
          </Tooltip>
          <Tooltip title="맨 아래로" placement="right" mouseEnterDelay={0}>
            <Button
              type="primary"
              shape="circle"
              icon={<VerticalAlignBottomOutlined />}
              size="large"
              onClick={scrollToBottom}
              className="shadow-lg"
            />
          </Tooltip>
        </div>
      </div>

      <div className="p-6 sm:p-10 max-w-6xl mx-auto">
      {/* 상단 제목 영역 (옵션) */}
      {title && (
        <header className="mb-8 pb-6 border-b border-[var(--border)]">
          <div className="flex items-center gap-2 text-[var(--wj-blue)] mb-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
            </svg>
            <span className="text-sm font-semibold uppercase tracking-wide">
              학습 자료
            </span>
          </div>
          <h1 className="text-3xl font-bold text-[var(--foreground)] mb-3">
            {title}
          </h1>
          {description && (
            <p className="text-base text-[var(--muted-foreground)] leading-relaxed">
              {description}
            </p>
          )}
        </header>
      )}

      {/* 본문 */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <div className="inline-block w-8 h-8 border-4 border-[var(--wj-blue)] border-t-transparent rounded-full animate-spin mb-4"></div>
            <p className="text-sm text-[var(--muted-foreground)]">로딩 중...</p>
          </div>
        </div>
      ) : error ? (
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <svg className="w-12 h-12 text-[var(--status-danger)] mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-sm text-[var(--muted-foreground)]">{error}</p>
          </div>
        </div>
      ) : (
        <>
        <article className="markdown-body">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeRaw]}
            components={{
              // 이미지에 로딩 에러 처리 추가
              img: ({ node, ...props }) => (
                <img 
                  {...props} 
                  loading="lazy"
                  onError={(e) => {
                    const target = e.target as HTMLImageElement;
                    target.style.display = 'none';
                  }}
                />
              ),
            }}
          >
            {content}
          </ReactMarkdown>
        </article>

          {/* 네비게이션 버튼 */}
          <div className="mt-12 pt-8 border-t border-[var(--border)]">
            <div className="flex items-center justify-between gap-4 relative">
              {/* 이전 단계 버튼 */}
              <div className="flex-1 flex justify-start">
                {prevLessonId ? (
                  <button
                    onClick={() => navigate(`/app/learning/${prevLessonId}`)}
                    className="
                      px-6 py-3 rounded-md
                      bg-[var(--surface)] border border-[var(--border)]
                      text-[var(--foreground)]
                      hover:bg-[var(--surface-elevated)]
                      transition-all
                      font-medium
                      flex items-center gap-2
                    "
                  >
                    <span>←</span>
                    <span>이전 단계</span>
                  </button>
                ) : null}
              </div>

              {/* 목록으로 버튼 (정확히 중앙) */}
              <div className="absolute left-1/2 -translate-x-1/2">
                <button
                  onClick={() => navigate("/app/learning")}
                  className="
                    px-6 py-3 rounded-md
                    bg-[var(--surface)] border border-[var(--border)]
                    text-[var(--foreground)]
                    hover:bg-[var(--surface-elevated)]
                    transition-all
                    font-medium
                    flex items-center gap-2
                  "
                >
                  <span>목록으로</span>
                </button>
              </div>

              {/* 다음 단계 또는 완료 버튼 */}
              <div className="flex-1 flex justify-end">
                {isLastLesson ? (
                  <button
                    onClick={() => navigate("/app/learning")}
                    className="
                      px-8 py-3 rounded-md
                      bg-[var(--status-success)] 
                      text-white
                      hover:opacity-90
                      transition-all
                      font-bold
                      flex items-center gap-2
                    "
                  >
                    <span>✓</span>
                    <span>학습 완료</span>
                  </button>
                ) : nextLessonId ? (
                  <button
                    onClick={() => navigate(`/app/learning/${nextLessonId}`)}
                    className="
                      px-8 py-3 rounded-md
                      bg-[var(--brand-main)]
                      text-[var(--brand-main-foreground)]
                      hover:bg-[var(--brand-sub2)]
                      transition-all
                      font-bold
                      flex items-center gap-2
                    "
                  >
                    <span>다음 단계</span>
                    <span>→</span>
                  </button>
                ) : null}
              </div>
            </div>
          </div>
        </>
      )}
      </div>
    </div>
  );
}