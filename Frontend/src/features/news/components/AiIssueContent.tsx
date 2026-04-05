import React, { useState, useEffect, useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { Settings } from "lucide-react";
import { Button, Modal, notification } from "antd";
import AiIssueSection from "./AiIssueSection";
import { useAiIssues } from "../hooks/useAiIssues";
import { useAuth } from "@/features/auth";
import InterestSelectionModal from "@/features/users/components/InterestSelectionModal";
import type { NewsIssue } from "../types/news";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";
import SelectableArticle from "@/components/SelectableArticle";
import { clearNewsCache } from "../api/newsApi";

const AiIssueContent: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const { sections, loading, error, updatedAt, refresh } = useAiIssues();
  const { user } = useAuth();
  const { askToChat } = useChatPanel();
  const [selectedIssue, setSelectedIssue] = useState<NewsIssue | null>(null);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isInterestModalOpen, setIsInterestModalOpen] = useState(false);
  const [selectedAnswer, setSelectedAnswer] = useState<"O" | "X" | null>(null);

  const articleHtml = useMemo(() => {
    if (!selectedIssue?.body) return "";
    return selectedIssue.body.replace(/\n/g, "<br />");
  }, [selectedIssue]);

  const onIssueClick = (issue: NewsIssue) => {
    setSelectedIssue(issue);
    setIsDialogOpen(true);
  };

  const onDialogClose = () => {
    setIsDialogOpen(false);
    setSelectedIssue(null);
    setSelectedAnswer(null); // 닫을 때 선택 초기화
    // 쿼리 파라미터 제거
    searchParams.delete("newsId");
    setSearchParams(searchParams, { replace: true });
  };

  // URL 쿼리 파라미터에서 newsId를 읽어서 해당 뉴스를 선택된 상태로 표시
  useEffect(() => {
    const newsIdParam = searchParams.get("newsId");
    if (newsIdParam && sections.length > 0 && !isDialogOpen) {
      const newsId = parseInt(newsIdParam, 10);
      if (!isNaN(newsId)) {
        // 모든 섹션에서 해당 ID의 뉴스 찾기
        for (const section of sections) {
          const issue = section.issues.find((issue) => issue.id === newsId);
          if (issue) {
            setSelectedIssue(issue);
            setIsDialogOpen(true);
            break;
          }
        }
      }
    }
  }, [searchParams, sections, isDialogOpen]);

  return (
    <div className="w-full max-w-6xl mx-auto px-6 py-8">
      {/* 관심 산업 수정 버튼 */}
      <section className="mb-6 flex items-start justify-end">
        <Button
          type="default"
          size="small"
          onClick={() => setIsInterestModalOpen(true)}
          className="flex items-center gap-2"
        >
          <Settings className="w-4 h-4" />
          관심산업 수정하기
        </Button>
      </section>

      {/* 헤더 */}
      <section className="mb-4">
        <div className="flex items-baseline space-x-2">
          <h2 className="text-lg font-semibold text-foreground">AI 이슈 요약</h2>
          <span className="text-xs text-muted-foreground">업데이트 일자: {updatedAt}</span>
        </div>

        {loading && <p className="text-xs text-muted-foreground">불러오는 중...</p>}
        {error && <p className="text-xs text-[var(--status-danger)]">{error}</p>}
      </section>

      {/* 섹션 */}
      <section className="space-y-6">
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <div className="inline-block w-8 h-8 border-4 border-[var(--brand-main)] border-t-transparent rounded-full animate-spin mb-4"></div>
              <p className="text-sm text-muted-foreground">뉴스를 불러오는 중...</p>
            </div>
          </div>
        ) : error ? (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <p className="text-sm text-[var(--status-danger)] mb-2">{error}</p>
              <p className="text-xs text-muted-foreground">
                잠시 후 다시 시도해주세요.
              </p>
            </div>
          </div>
        ) : sections.length === 0 ? (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <p className="text-sm text-muted-foreground mb-2">
                관심 산업과 관련된 뉴스가 없습니다.
              </p>
              <p className="text-xs text-muted-foreground">
                관심 산업을 수정하거나 나중에 다시 확인해주세요.
              </p>
            </div>
          </div>
        ) : (
          sections.map((section) => (
            <AiIssueSection
              key={section.id}
              section={section}
              onIssueClick={onIssueClick}
            />
          ))
        )}
      </section>

      {/* 모달 */}
      <Modal
        open={isDialogOpen}
        onCancel={onDialogClose}
        footer={null}
        width={900}
        style={{ top: 20 }}
        styles={{ body: { maxHeight: "85vh", overflowY: "auto" } }}
        className="news-detail-modal"
      >
        {selectedIssue && (
          <>
            {/* 헤더 */}
            <div className="mb-6">
              <h2 className="text-2xl font-bold mb-3 text-foreground leading-tight">
                {selectedIssue.title}
              </h2>
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center px-3 py-1 rounded-full bg-[var(--wj-blue)] text-white text-xs font-semibold">
                  {selectedIssue.category}
                </span>
                <span className="text-xs text-muted-foreground">
                  • {selectedIssue.meta}
                </span>
              </div>
            </div>

            {/* AI 핵심 요약 */}
            {selectedIssue.summary && (
              <div className="mb-6 p-4 bg-[var(--wj-pastel-blue)] border border-[var(--wj-blue)]/30 rounded-lg">
                <div className="flex items-start gap-2">
                  <div className="flex-shrink-0 w-5 h-5 rounded-full bg-[var(--wj-blue)] flex items-center justify-center mt-0.5">
                    <span className="text-white text-xs font-bold">i</span>
                  </div>
                  <div className="flex-1">
                    <h3 className="text-sm font-semibold mb-2 text-[var(--wj-blue)]">AI 핵심 요약</h3>
                    <p className="text-sm text-foreground leading-relaxed">
                      {selectedIssue.summary}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* 본문 */}
            <div className="mb-6 text-sm text-foreground leading-relaxed">
              <SelectableArticle content={articleHtml} onAskToChat={askToChat} />
            </div>

            {/* 핵심 포인트 파악하기 - O/X 퀴즈 */}
            {selectedIssue.question && selectedIssue.answer && (
              <div className="mt-6 p-5 bg-surface border border-[var(--border)] rounded-lg shadow-sm">
                <h3 className="text-base font-bold mb-4 text-foreground">핵심 포인트 파악하기</h3>
                <p className="text-sm font-medium mb-4 text-foreground">
                  {selectedIssue.question}
                </p>
                <div className="flex items-center gap-4">
                  <button
                    type="button"
                    className={`flex-1 h-20 border-2 rounded-lg flex items-center justify-center text-2xl font-bold transition-colors ${
                      selectedAnswer === "O"
                        ? selectedIssue.answer === "O"
                          ? "border-[var(--status-success)] text-[var(--status-success)] bg-[var(--status-success-bg)]"
                          : "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)]"
                        : selectedAnswer === "X"
                          ? selectedIssue.answer === "O"
                            ? "border-[var(--status-success)] text-[var(--status-success)] bg-[var(--status-success-bg)] opacity-70"
                            : "border-[var(--border)] text-muted-foreground opacity-50"
                          : "border-[var(--border)] text-foreground hover:bg-muted"
                    }`}
                    onClick={() => {
                      setSelectedAnswer("O");
                      if (selectedIssue.answer === "O") {
                        notification.success({
                          message: "정답입니다! 👍",
                          placement: "topRight",
                          duration: 2,
                        });
                      } else {
                        notification.error({
                          message: "틀렸습니다. 다시 생각해보세요.",
                          placement: "topRight",
                          duration: 2,
                        });
                      }
                    }}
                    disabled={selectedAnswer !== null}
                  >
                    O
                  </button>
                  <button
                    type="button"
                    className={`flex-1 h-20 border-2 rounded-lg flex items-center justify-center text-2xl font-bold transition-colors ${
                      selectedAnswer === "X"
                        ? selectedIssue.answer === "X"
                          ? "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)]"
                          : "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)]"
                        : selectedAnswer === "O"
                          ? selectedIssue.answer === "X"
                            ? "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)] opacity-70"
                            : "border-[var(--border)] text-muted-foreground opacity-50"
                          : "border-[var(--border)] text-foreground hover:bg-muted"
                    }`}
                    onClick={() => {
                      setSelectedAnswer("X");
                      if (selectedIssue.answer === "X") {
                        notification.success({
                          message: "정답입니다! 👍",
                          placement: "topRight",
                          duration: 2,
                        });
                      } else {
                        notification.error({
                          message: "틀렸습니다. 다시 생각해보세요.",
                          placement: "topRight",
                          duration: 2,
                        });
                      }
                    }}
                    disabled={selectedAnswer !== null}
                  >
                    X
                  </button>
                </div>
                {selectedAnswer && selectedIssue.commentary && (
                  <div className="mt-4 p-3 bg-muted border border-[var(--border)] rounded-lg">
                    <p className="text-xs font-semibold text-foreground mb-1">💡 해설</p>
                    <p className="text-xs text-foreground leading-relaxed">
                      {selectedIssue.commentary}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* 생각해볼 점 (followUpQuestions) - 기존 유지 */}
            {selectedIssue.followUpQuestions.length > 0 && (
              <div className="mt-6 p-4 bg-muted border border-[var(--border)] rounded-lg">
                <h3 className="text-sm font-semibold mb-2 text-foreground">🧠 생각해 볼 점</h3>
                <ul className="text-sm text-foreground space-y-3">
                  {selectedIssue.followUpQuestions.map((q, idx) => (
                    <li key={idx}>
                      <p className="font-medium">{q.question}</p>
                      {q.context && (
                        <p className="text-xs text-muted-foreground mt-1">
                          {q.context}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* 원문 링크 및 닫기 버튼 */}
            <div className="mt-8 flex items-center justify-between pt-4 border-t border-[var(--border)]">
              {selectedIssue.url && (
                <a
                  href={selectedIssue.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-sm text-[var(--wj-blue)] hover:underline flex items-center gap-1"
                >
                  원문 보기
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </a>
              )}
              <Button
                type="primary"
                onClick={onDialogClose}
                className="ml-auto"
              >
                닫기
              </Button>
            </div>
          </>
        )}
      </Modal>

      {/* 관심 산업 수정 모달 */}
      <InterestSelectionModal
        isOpen={isInterestModalOpen}
        onClose={() => setIsInterestModalOpen(false)}
        onComplete={() => {
          console.log("[AiIssueContent] 관심 산업 수정 완료, 뉴스 새로고침");
          setIsInterestModalOpen(false);
          // 프론트엔드 캐시 무효화
          clearNewsCache();
          // 관심 산업 수정 후 뉴스 새로고침
          refresh();
          // 성공 알림 표시
          notification.success({
            message: "관심산업이 변경되었습니다",
            description: "새로운 관심 산업에 맞는 뉴스가 표시됩니다.",
            placement: "topRight",
            duration: 3,
          });
        }}
        isFirstTime={false}
      />
    </div>
  );
};

export default AiIssueContent;
