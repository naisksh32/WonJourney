import React, { useRef, useState, useEffect, useMemo } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button, DatePicker } from "antd";
import dayjs, { Dayjs } from "dayjs";
import type { IndustrySection, NewsIssue } from "../types/news";
import AiIssueCard from "./AiIssueCard";

interface AiIssueSectionProps {
  section: IndustrySection;
  onIssueClick?: (issue: NewsIssue) => void;
}

const AiIssueSection: React.FC<AiIssueSectionProps> = ({
  section,
  onIssueClick,
}) => {
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const [canScrollLeft, setCanScrollLeft] = useState(false);
  const [canScrollRight, setCanScrollRight] = useState(true);
  const [selectedDate, setSelectedDate] = useState<Dayjs | null>(null);

  const checkScrollability = () => {
    if (scrollContainerRef.current) {
      const { scrollLeft, scrollWidth, clientWidth } = scrollContainerRef.current;
      setCanScrollLeft(scrollLeft > 0);
      setCanScrollRight(scrollLeft < scrollWidth - clientWidth - 10);
    }
  };

  // 뉴스가 있는 날짜 목록 추출 (useMemo로 메모이제이션)
  const availableDates = useMemo(() => {
    const dates = new Set<string>();
    section.issues.forEach((issue) => {
      if (!issue.meta || issue.meta === "날짜 없음") return;
      // meta 형식: "YYYY. M. D." 또는 다른 형식일 수 있음
      let issueDate = dayjs(issue.meta, "YYYY. M. D.", true);
      if (!issueDate.isValid()) {
        issueDate = dayjs(issue.meta, "YYYY-MM-DD", true);
      }
      if (!issueDate.isValid()) {
        issueDate = dayjs(issue.meta);
      }
      if (issueDate.isValid()) {
        dates.add(issueDate.format("YYYY-MM-DD"));
      }
    });
    return dates;
  }, [section.issues]);

  // 날짜 필터링된 뉴스 (useMemo로 메모이제이션)
  const filteredIssues = useMemo(() => {
    if (!selectedDate) return section.issues;
    
    return section.issues.filter((issue) => {
      if (!issue.meta || issue.meta === "날짜 없음") return false;
      // meta 형식: "YYYY. M. D." 또는 다른 형식일 수 있음
      // 여러 형식 시도
      let issueDate = dayjs(issue.meta, "YYYY. M. D.", true);
      if (!issueDate.isValid()) {
        issueDate = dayjs(issue.meta, "YYYY-MM-DD", true);
      }
      if (!issueDate.isValid()) {
        issueDate = dayjs(issue.meta);
      }
      return issueDate.isValid() && issueDate.isSame(selectedDate, "day");
    });
  }, [section.issues, selectedDate]);

  // 뉴스가 없는 날짜 비활성화
  const disabledDate = (current: Dayjs) => {
    if (!current) return true;
    const dateStr = current.format("YYYY-MM-DD");
    return !availableDates.has(dateStr);
  };

  useEffect(() => {
    checkScrollability();
    const container = scrollContainerRef.current;
    if (container) {
      container.addEventListener("scroll", checkScrollability);
      // 리사이즈 이벤트도 감지
      const resizeObserver = new ResizeObserver(checkScrollability);
      resizeObserver.observe(container);
      return () => {
        container.removeEventListener("scroll", checkScrollability);
        resizeObserver.disconnect();
      };
    }
  }, [filteredIssues]);


  const scroll = (direction: "left" | "right") => {
    if (scrollContainerRef.current) {
      const scrollAmount = scrollContainerRef.current.clientWidth * 0.8;
      const newScrollLeft =
        scrollContainerRef.current.scrollLeft +
        (direction === "left" ? -scrollAmount : scrollAmount);
      scrollContainerRef.current.scrollTo({
        left: newScrollLeft,
        behavior: "smooth",
      });
    }
  };

  // 뉴스가 없는 경우 플레이스홀더 표시
  if (filteredIssues.length === 0 && !selectedDate) {
    return (
      <div className="bg-surface rounded-xl shadow-sm p-5">
        <div className="inline-flex items-center px-3 py-1 rounded-full bg-[var(--wj-blue)] text-white text-xs font-semibold mb-4">
          {section.category}
        </div>

        {/* 플레이스홀더 */}
        <div className="flex items-center justify-center py-20 bg-surface rounded-lg">
          <div className="text-center">
            <p className="text-sm text-muted-foreground mb-2">
              해당 뉴스를 열심히 요약중입니다!
            </p>
            <p className="text-xs text-muted-foreground">
              잠시만 기다려주세요
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-surface rounded-xl shadow-sm p-5">
      <div className="flex items-center justify-between mb-4">
        <div className="inline-flex items-center px-3 py-1 rounded-full bg-[var(--wj-blue)] text-white text-xs font-semibold">
          {section.category}
        </div>
        <div className="flex items-center gap-2">
          <DatePicker
            size="small"
            placeholder="전체 날짜"
            value={selectedDate}
            onChange={(date) => setSelectedDate(date)}
            format="YYYY-MM-DD"
            allowClear
            disabledDate={disabledDate}
            style={{ width: 140 }}
            className="text-foreground"
          />
          {selectedDate && (
            <Button
              size="small"
              type="text"
              onClick={() => setSelectedDate(null)}
              className="text-xs text-foreground"
            >
              전체 보기
            </Button>
          )}
        </div>
      </div>

      {/* 슬라이드 컨테이너 */}
      <div className="relative">
        {/* 왼쪽 스크롤 버튼 */}
        {canScrollLeft && (
          <Button
            variant="outline"
            size="icon"
            className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-surface/90 shadow-lg text-foreground"
            onClick={() => scroll("left")}
          >
            <ChevronLeft className="w-4 h-4 text-foreground" />
          </Button>
        )}

        {/* 카드 슬라이드 영역 */}
        <div
          ref={scrollContainerRef}
          className="flex gap-4 overflow-x-auto scrollbar-hide scroll-smooth pb-2"
        >
          {filteredIssues.length === 0 && selectedDate ? (
            <div className="flex items-center justify-center w-full py-20">
              <div className="text-center">
                <p className="text-sm text-muted-foreground mb-2">
                  {selectedDate.format("YYYY년 MM월 DD일")}에 해당하는 뉴스가 없습니다.
                </p>
                <Button size="small" onClick={() => setSelectedDate(null)} className="text-foreground">
                  날짜 필터 제거
                </Button>
              </div>
            </div>
          ) : (
            filteredIssues.map((issue) => (
              <div
                key={`${section.id}-${issue.id}`}
                className="flex-shrink-0 w-full md:w-[calc(33.333%-0.67rem)] min-w-[280px] max-w-[400px]"
              >
                <AiIssueCard
                  issue={issue}
                  onClick={() => onIssueClick?.(issue)}
                />
              </div>
            ))
          )}
        </div>

        {/* 오른쪽 스크롤 버튼 */}
        {canScrollRight && (
          <Button
            variant="outline"
            size="icon"
            className="absolute right-0 top-1/2 -translate-y-1/2 z-10 bg-surface/90 shadow-lg text-foreground"
            onClick={() => scroll("right")}
          >
            <ChevronRight className="w-4 h-4 text-foreground" />
          </Button>
        )}
      </div>
    </div>
  );
};

export default AiIssueSection;
