import { Card } from "antd";
import { LayoutDashboard, TrendingUp, TrendingDown, ArrowRight, Loader2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import type { Portfolio } from "@/types/portfolio";

interface PortfolioSummaryCardProps {
  portfolio: Portfolio | null;
  currentValue?: number;
  returnRate?: number;
  isLoading?: boolean;
}

export function PortfolioSummaryCard({
  portfolio,
  currentValue,
  returnRate,
  isLoading,
}: PortfolioSummaryCardProps) {
  const navigate = useNavigate();

  if (isLoading) {
    return (
      <Card loading>
      </Card>
    );
  }

  if (!portfolio) {
    return (
      <Card>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-xs font-medium text-muted-foreground mb-1">대표 포트폴리오</h3>
            <p className="text-xs text-muted-foreground">포트폴리오가 없습니다</p>
          </div>
        </div>
      </Card>
    );
  }

  const isPositive = (returnRate || 0) >= 0;
  const formattedValue = currentValue
    ? currentValue.toLocaleString(undefined, { maximumFractionDigits: 0 })
    : portfolio.budget.toLocaleString(undefined, { maximumFractionDigits: 0 });
  const formattedReturnRate = returnRate !== undefined
    ? `${isPositive ? "+" : ""}${returnRate.toFixed(2)}%`
    : "-";

  return (
    <Card
      className="hover:shadow-md transition-all duration-300 cursor-pointer group"
      onClick={() => navigate("/app/portfolio")}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <LayoutDashboard className="h-4 w-4 text-[var(--brand-main)] flex-shrink-0" />
          <h3 className="text-sm font-semibold text-foreground truncate">{portfolio.name}</h3>
        </div>
        <ArrowRight className="h-4 w-4 text-muted-foreground group-hover:text-[var(--brand-main)] transition-colors flex-shrink-0" />
      </div>

      <div className="grid grid-cols-3 gap-3 pt-3 border-t border-border">
        {/* 현재 가치 */}
        <div>
          <p className="text-xs text-muted-foreground mb-1">현재 가치</p>
          <p className="text-sm font-medium text-foreground">
            {currentValue !== undefined ? (
              `₩${formattedValue}`
            ) : (
              <span className="text-muted-foreground">-</span>
            )}
          </p>
        </div>

        {/* 수익률 */}
        <div>
          <p className="text-xs text-muted-foreground mb-1">등락률</p>
          {returnRate !== undefined ? (
            <div className="flex items-center gap-1">
              {isPositive ? (
                <TrendingUp className="h-3 w-3 text-market-positive" />
              ) : (
                <TrendingDown className="h-3 w-3 text-market-negative" />
              )}
              <p className={`text-sm font-medium ${isPositive ? "text-market-positive" : "text-market-negative"}`}>
                {formattedReturnRate}
              </p>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">-</p>
          )}
        </div>

        {/* 자산 개수 */}
        <div>
          <p className="text-xs text-muted-foreground mb-1">보유 자산</p>
          <p className="text-sm font-medium text-foreground">{portfolio.assets.length}개</p>
        </div>
      </div>
    </Card>
  );
}

