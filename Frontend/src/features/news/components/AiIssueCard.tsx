import React from "react";
import { Skeleton } from "antd";
import type { NewsIssue } from "../types/news";

interface AiIssueCardProps {
  issue: NewsIssue;
  onClick?: () => void;
}

const AiIssueCard: React.FC<AiIssueCardProps> = ({ issue, onClick }) => {
  // 감성 분석 결과를 기업별로 표시
  console.log(`[AiIssueCard] 뉴스 ID ${issue.id} 감성 분석 데이터:`, issue.sentiment);
  
  const sentimentItems = issue.sentiment
    ? Object.entries(issue.sentiment).map(([company, sentiment]) => {
        console.log(`[AiIssueCard] 감성 분석 항목: ${company} = ${sentiment}`);
        return {
        company,
        sentiment: sentiment as "긍정" | "부정" | "중립",
        };
      })
    : [];
  
  console.log(`[AiIssueCard] 감성 분석 항목 개수: ${sentimentItems.length}`);

  const getSentimentColor = (sentiment: "긍정" | "부정" | "중립") => {
    switch (sentiment) {
      case "긍정":
        return "bg-status-success text-[var(--status-success)] border-[var(--status-success)]/30";
      case "부정":
        return "bg-status-danger text-[var(--status-danger)] border-[var(--status-danger)]/30";
      case "중립":
        return "bg-muted text-muted-foreground border-[var(--border)]";
      default:
        return "bg-muted text-muted-foreground border-[var(--border)]";
    }
  };

  const getSentimentLabel = (sentiment: "긍정" | "부정" | "중립") => {
    switch (sentiment) {
      case "긍정":
        return "호재";
      case "부정":
        return "악재";
      case "중립":
        return "중립";
      default:
        return "중립";
    }
  };

  return (
    <button
      type="button"
      onClick={onClick}
      className="text-left border border-[var(--border)] rounded-lg p-4 hover:shadow-md transition-shadow bg-card w-full cursor-pointer"
    >
      <h3 className="text-sm font-semibold text-foreground mb-2 line-clamp-2">
        {issue.title}
      </h3>

      {/* 구분선 */}
      <hr className="border-[var(--border)] my-3" />

      {/* 감성 분석 결과 */}
      {issue.sentiment === undefined || issue.sentiment === null ? (
        // 로딩 중 (undefined 또는 null일 때) - Skeleton 표시
        <div className="mb-3">
          <Skeleton.Input active size="small" style={{ width: 120, height: 24 }} />
        </div>
      ) : sentimentItems.length > 0 ? (
        // 감성 분석 결과 표시
        <div className="mb-3 flex flex-wrap gap-2">
          {sentimentItems.map((item, idx) => (
            <span
              key={idx}
              className={`inline-flex items-center px-2 py-1 rounded-md text-xs font-medium border ${getSentimentColor(
                item.sentiment
              )}`}
            >
              <span className="font-semibold mr-1">{item.company}</span>
              <span>{getSentimentLabel(item.sentiment)}</span>
            </span>
          ))}
        </div>
      ) : (
        // 감성 분석 결과가 빈 객체인 경우
        <div className="mb-3 text-xs text-muted-foreground">감성 분석 결과 없음</div>
      )}

      <p className="text-xs text-foreground mb-3 line-clamp-4 leading-relaxed">
        {issue.summary}
      </p>

      <div className="text-[11px] text-muted-foreground">{issue.meta}</div>
    </button>
  );
};

export default AiIssueCard;
