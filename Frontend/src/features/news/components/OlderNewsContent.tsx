import React, { useState, useEffect, useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { Button, Card, DatePicker, Spin, Empty, Modal, notification } from "antd";
import { Calendar, ChevronLeft, ChevronRight } from "lucide-react";
import { fetchOlderNews } from "../api/newsApi";
import type { NewsArticle, NewsApiResponse } from "../types/news";
import { useAuth } from "@/features/auth";
import SelectableArticle from "@/components/SelectableArticle";
import { useChatPanel } from "@/features/chat/contexts/ChatContext";
import dayjs from "dayjs";
import type { Dayjs } from "dayjs";

const OlderNewsContent: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user } = useAuth();
  const { askToChat } = useChatPanel();
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedNews, setSelectedNews] = useState<NewsArticle | null>(null);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [beforeDate, setBeforeDate] = useState<Dayjs | null>(null);
  const [selectedAnswer, setSelectedAnswer] = useState<"O" | "X" | null>(null);
  const [currentPage, setCurrentPage] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const pageSize = 20;

  const articleHtml = useMemo(() => {
    if (!selectedNews?.body) return "";
    return selectedNews.body.replace(/\n/g, "<br />");
  }, [selectedNews]);

  // 뉴스 조회
  const loadNews = async (page: number = 0, date?: Dayjs | null) => {
    if (!user) return;

    try {
      setIsLoading(true);
      setError(null);
      
      const offset = page * pageSize;
      const dateStr = date ? date.format("YYYY-MM-DD") : undefined;
      
      console.log("[OlderNewsContent] 뉴스 조회 시작", { page, offset, dateStr });
      
      const response: NewsApiResponse = await fetchOlderNews(dateStr, pageSize, offset);
      
      if (response.status === "success" && response.data) {
        const newsList = response.data.news || [];
        setNews(newsList);
        setHasMore(newsList.length === pageSize);
        console.log("[OlderNewsContent] ✅ 뉴스 조회 완료:", { count: newsList.length, hasMore: newsList.length === pageSize });
      } else {
        throw new Error("뉴스 데이터 형식이 올바르지 않습니다.");
      }
    } catch (err: any) {
      console.error("[OlderNewsContent] ❌ 뉴스 조회 실패:", err);
      setError(err.message || "뉴스를 불러오는 데 실패했습니다.");
      setNews([]);
    } finally {
      setIsLoading(false);
    }
  };

  // 초기 로드 및 날짜 변경 시
  useEffect(() => {
    if (user) {
      loadNews(currentPage, beforeDate);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, beforeDate, currentPage]);

  // URL 쿼리 파라미터에서 newsId 읽기
  useEffect(() => {
    const newsIdParam = searchParams.get("newsId");
    if (newsIdParam && news.length > 0 && !isDialogOpen) {
      const newsId = parseInt(newsIdParam, 10);
      if (!isNaN(newsId)) {
        const found = news.find((n) => n.id === newsId);
        if (found) {
          setSelectedNews(found);
          setIsDialogOpen(true);
        }
      }
    }
  }, [searchParams, news, isDialogOpen]);

  const onNewsClick = (article: NewsArticle) => {
    setSelectedNews(article);
    setIsDialogOpen(true);
    searchParams.set("newsId", article.id.toString());
    setSearchParams(searchParams, { replace: true });
  };

  const onDialogClose = () => {
    setIsDialogOpen(false);
    setSelectedNews(null);
    setSelectedAnswer(null); // 닫을 때 선택 초기화
    searchParams.delete("newsId");
    setSearchParams(searchParams, { replace: true });
  };

  const handleDateChange = (date: Dayjs | null) => {
    setBeforeDate(date);
    setCurrentPage(0); // 날짜 변경 시 첫 페이지로
  };

  const handlePrevPage = () => {
    if (currentPage > 0) {
      setCurrentPage(currentPage - 1);
    }
  };

  const handleNextPage = () => {
    if (hasMore) {
      setCurrentPage(currentPage + 1);
    }
  };

  return (
    <div className="w-full max-w-6xl mx-auto px-6 py-8">
      {/* 헤더 및 필터 */}
      <section className="mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-foreground">이전 뉴스 조회</h2>
          <div className="flex items-center gap-3">
            <DatePicker
              placeholder="이 날짜 이전의 뉴스"
              value={beforeDate}
              onChange={handleDateChange}
              format="YYYY-MM-DD"
              allowClear
              suffixIcon={<Calendar className="w-4 h-4 text-foreground" />}
              className="text-foreground"
            />
          </div>
        </div>
      </section>

      {/* 뉴스 목록 */}
      <section>
        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Spin size="large" />
          </div>
        ) : error ? (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <p className="text-sm text-[var(--status-danger)] mb-2">{error}</p>
              <Button onClick={() => loadNews(currentPage, beforeDate)} className="text-foreground">다시 시도</Button>
            </div>
          </div>
        ) : news.length === 0 ? (
          <Empty
            description="조회된 뉴스가 없습니다"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
              {news.map((article) => (
                <Card
                  key={article.id}
                  hoverable
                  className="cursor-pointer"
                  onClick={() => onNewsClick(article)}
                  title={
                    <div className="line-clamp-2 text-sm font-semibold text-foreground">
                      {article.title || "제목 없음"}
                    </div>
                  }
                  extra={
                    <span className="text-xs text-muted-foreground">
                      {article.created_at
                        ? dayjs(article.created_at).format("YYYY-MM-DD")
                        : ""}
                    </span>
                  }
                >
                  {article.summary && (
                    <p className="text-xs text-foreground line-clamp-3 mb-2">
                      {article.summary}
                    </p>
                  )}
                  {article.keyword && (
                    <div className="flex flex-wrap gap-1 mt-2">
                      <span className="text-xs px-2 py-1 bg-[var(--wj-pastel-blue)] text-[var(--wj-blue)] rounded">
                        {article.keyword}
                      </span>
                    </div>
                  )}
                </Card>
              ))}
            </div>

            {/* 페이지네이션 */}
            <div className="flex items-center justify-center gap-4">
              <Button
                icon={<ChevronLeft className="w-4 h-4 text-foreground" />}
                onClick={handlePrevPage}
                disabled={currentPage === 0 || isLoading}
                className="text-foreground"
              >
                이전
              </Button>
              <span className="text-sm text-muted-foreground">
                페이지 {currentPage + 1}
              </span>
              <Button
                icon={<ChevronRight className="w-4 h-4 text-foreground" />}
                onClick={handleNextPage}
                disabled={!hasMore || isLoading}
                className="text-foreground"
              >
                다음
              </Button>
            </div>
          </>
        )}
      </section>

      {/* 뉴스 상세 모달 */}
      {selectedNews && (
        <Modal
          open={isDialogOpen}
          onCancel={onDialogClose}
          footer={null}
          width={900}
          style={{ top: 20 }}
          styles={{ body: { maxHeight: "85vh", overflowY: "auto" } }}
          className="news-detail-modal"
        >
          {/* 헤더 */}
          <div className="mb-6">
            <h2 className="text-2xl font-bold mb-3 text-foreground leading-tight">
              {selectedNews.title || "제목 없음"}
            </h2>
            <div className="flex items-center gap-2">
              {selectedNews.keyword && (
                <span className="inline-flex items-center px-3 py-1 rounded-full bg-[var(--wj-blue)] text-white text-xs font-semibold">
                  {selectedNews.keyword}
                </span>
              )}
              {selectedNews.created_at && (
                <span className="text-xs text-muted-foreground">
                  • {dayjs(selectedNews.created_at).format("YYYY. M. D.")}
                </span>
              )}
            </div>
          </div>

          {/* AI 핵심 요약 */}
          {selectedNews.summary && (
            <div className="mb-6 p-4 bg-[var(--wj-pastel-blue)] border border-[var(--wj-blue)]/30 rounded-lg">
              <div className="flex items-start gap-2">
                <div className="flex-shrink-0 w-5 h-5 rounded-full bg-[var(--wj-blue)] flex items-center justify-center mt-0.5">
                  <span className="text-white text-xs font-bold">i</span>
                </div>
                <div className="flex-1">
                  <h3 className="text-sm font-semibold mb-2 text-[var(--wj-blue)]">AI 핵심 요약</h3>
                  <p className="text-sm text-foreground leading-relaxed">
                    {selectedNews.summary}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* 본문 */}
          <div className="mb-6 text-sm text-foreground leading-relaxed">
            <SelectableArticle content={articleHtml} onAskToChat={askToChat} />
          </div>

          {/* 핵심 포인트 파악하기 */}
          {selectedNews.question && selectedNews.answer && (
            <div className="mt-6 p-5 bg-surface border border-[var(--border)] rounded-lg shadow-sm">
              <h3 className="text-base font-bold mb-4 text-foreground">핵심 포인트 파악하기</h3>
              <p className="text-sm font-medium mb-4 text-foreground">
                {selectedNews.question}
              </p>
              <div className="flex items-center gap-4">
                <button
                  type="button"
                  className={`flex-1 h-20 border-2 rounded-lg flex items-center justify-center text-2xl font-bold transition-colors ${
                    selectedAnswer === "O"
                      ? selectedNews.answer === "O"
                        ? "border-[var(--status-success)] text-[var(--status-success)] bg-[var(--status-success-bg)]"
                        : "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)]"
                      : selectedAnswer === "X"
                        ? selectedNews.answer === "O"
                          ? "border-[var(--status-success)] text-[var(--status-success)] bg-[var(--status-success-bg)] opacity-70"
                          : "border-[var(--border)] text-muted-foreground opacity-50"
                        : "border-[var(--border)] text-foreground hover:bg-muted"
                  }`}
                  onClick={() => {
                    setSelectedAnswer("O");
                    if (selectedNews.answer === "O") {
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
                      ? selectedNews.answer === "X"
                        ? "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)]"
                        : "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)]"
                      : selectedAnswer === "O"
                        ? selectedNews.answer === "X"
                          ? "border-[var(--status-danger)] text-[var(--status-danger)] bg-[var(--status-danger-bg)] opacity-70"
                          : "border-[var(--border)] text-muted-foreground opacity-50"
                        : "border-[var(--border)] text-foreground hover:bg-muted"
                  }`}
                  onClick={() => {
                    setSelectedAnswer("X");
                    if (selectedNews.answer === "X") {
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
              {selectedAnswer && selectedNews.commentary && (
                <div className="mt-4 p-3 bg-muted border border-[var(--border)] rounded-lg">
                  <p className="text-xs font-semibold text-foreground mb-1">💡 해설</p>
                  <p className="text-xs text-foreground leading-relaxed">
                    {selectedNews.commentary}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* 원문 링크 및 닫기 버튼 */}
          <div className="mt-8 flex items-center justify-between pt-4 border-t border-[var(--border)]">
            {selectedNews.url && (
              <a
                href={selectedNews.url}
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
        </Modal>
      )}
    </div>
  );
};

export default OlderNewsContent;

