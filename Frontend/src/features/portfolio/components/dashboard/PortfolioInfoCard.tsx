import { Card, Button, Tooltip } from "antd";
import { Star, Pencil, Trash2, Loader2, LayoutDashboard } from "lucide-react";
import type { Portfolio } from "@/features/portfolio/App";

interface PortfolioInfoCardProps {
  portfolio: Portfolio;
  defaultPortfolioId: number | null;
  isLoading: boolean;
  isRefreshing: boolean;
  currentValue?: number;
  returnRate?: number;
  lastUpdated?: Date | null;
  onSetDefault: (portfolio: Portfolio) => void;
  onEdit: (portfolio: Portfolio) => void;
  onDelete: (id: string) => void;
  onRefresh: () => void;
  showDashboardButton?: boolean;
  onDashboardClick?: () => void;
}

export function PortfolioInfoCard({
  portfolio,
  defaultPortfolioId,
  isLoading,
  isRefreshing,
  currentValue,
  returnRate,
  lastUpdated,
  onSetDefault,
  onEdit,
  onDelete,
  onRefresh,
  showDashboardButton = false,
  onDashboardClick,
}: PortfolioInfoCardProps) {
  return (
    <Card className="p-6 mb-6 bg-gradient-to-br from-brand-main/5 to-brand-sub2/5 border-brand-main/20 overflow-hidden">
      <div className="space-y-4">
        {/* Header with name and action buttons */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Tooltip title={portfolio.portfolio_id === defaultPortfolioId ? "대표 포트폴리오 해제" : "대표 포트폴리오로 설정"}>
              <button
                onClick={() => onSetDefault(portfolio)}
                className={`p-1 rounded transition-colors ${
                  portfolio.portfolio_id === defaultPortfolioId
                    ? "text-[var(--wj-yellow)] hover:opacity-80"
                    : "text-muted-foreground hover:text-[var(--wj-yellow)]"
                }`}
              >
                <Star
                  className={`h-5 w-5 ${portfolio.portfolio_id === defaultPortfolioId ? "fill-current" : ""}`}
                />
              </button>
            </Tooltip>
            <h3 className="font-semibold text-lg truncate">{portfolio.name}</h3>
          </div>
          <div className="flex gap-2">
            {showDashboardButton && onDashboardClick ? (
              <Button size="small" type="text" onClick={onDashboardClick}>
                <LayoutDashboard className="h-4 w-4 mr-1" style={{ color: "var(--foreground)" }} />
                대시보드
              </Button>
            ) : (
              <>
                {portfolio.name.includes("내 포트폴리오") ? (
                  <Tooltip title="연동한 포트폴리오는 수정할 수 없어요!">
                    <span>
                      <Button size="small" type="text" disabled>
                        <Pencil className="h-4 w-4" style={{ color: "var(--muted-foreground)" }} />
                      </Button>
                    </span>
                  </Tooltip>
                ) : (
                  <Button size="small" type="text" onClick={() => onEdit(portfolio)}>
                    <Pencil className="h-4 w-4" style={{ color: "var(--foreground)" }} />
                  </Button>
                )}
                <Button size="small" type="text" onClick={() => onDelete(portfolio.id)}>
                  <Trash2 className="h-4 w-4" style={{ color: "var(--status-danger)" }} />
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Financial Info */}
        <div className="grid grid-cols-3 gap-4 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
          <div>
            <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
              총 예산
            </p>
            <p className="text-sm font-medium mt-1">₩{portfolio.budget.toLocaleString("ko-KR")}</p>
          </div>

          {isLoading ? (
            <div>
              <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                현재 가치
              </p>
              <div className="flex items-center gap-2 mt-1">
                <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                <p className="text-sm text-muted-foreground">로딩 중...</p>
              </div>
            </div>
          ) : currentValue !== undefined ? (
            <div>
              <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                현재 가치
              </p>
              <p
                className={`text-sm font-medium mt-1 ${
                  currentValue >= portfolio.budget ? "text-status-success" : "text-status-danger"
                }`}
              >
                ₩{currentValue.toLocaleString("ko-KR")}
              </p>
            </div>
          ) : null}

          {isLoading ? (
            <div>
              <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                수익률
              </p>
              <div className="flex items-center gap-2 mt-1">
                <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                <p className="text-sm text-muted-foreground">로딩 중...</p>
              </div>
            </div>
          ) : returnRate !== undefined ? (
            <div>
              <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                수익률
              </p>
              <p
                className={`text-sm font-medium mt-1 ${returnRate >= 0 ? "text-status-success" : "text-status-danger"}`}
              >
                {returnRate >= 0 ? "+" : ""}
                {returnRate.toFixed(2)}%
              </p>
            </div>
          ) : null}
        </div>
        
        {/* 마지막 업데이트 - 오른쪽 아래 */}
        {lastUpdated && (
          <div className="flex justify-end pt-2 mt-2 border-t" style={{ borderColor: "var(--border)" }}>
            <p className="text-xs text-muted-foreground">
              마지막 업데이트: {lastUpdated.toLocaleTimeString("ko-KR")}
            </p>
          </div>
        )}
      </div>
    </Card>
  );
}

