import { Card, Skeleton, Popover } from "antd";
import { ArrowUp, ArrowDown, Info } from "lucide-react";

interface MarketData {
  price?: number;  // 주식/지수용
  rate?: number;   // 환율용
  change: number;
  change_rate: number;
  name?: string;
  index_name?: string;
  currency?: string;
}

interface MarketOverviewCardProps {
  title: string;
  data: MarketData | null;
  isLoading?: boolean;
  description?: string;
}

export function MarketOverviewCard({ title, data, isLoading, description }: MarketOverviewCardProps) {

  if (isLoading) {
    return (
      <Card className="min-w-[280px]">
        <Skeleton active paragraph={{ rows: 2 }} />
      </Card>
    );
  }

  if (!data) {
    return (
      <Card className="min-w-[280px]">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-foreground">{title}</h3>
          <p className="text-sm text-muted-foreground">데이터 없음</p>
        </div>
      </Card>
    );
  }

  const value = data.rate !== undefined ? data.rate : (data.price || 0);
  const change = data.change || 0;
  const changeRate = data.change_rate || 0;
  // change와 changeRate의 부호를 모두 확인 (둘 다 음수면 하락)
  const isPositive = change >= 0 && changeRate >= 0;

  // 트리맵과 동일한 색상 규칙: 상승=녹색, 하락=빨간색 (CSS 변수 사용)
  const priceColor = isPositive ? "text-market-positive" : "text-market-negative";
  const changeColor = isPositive ? "text-market-positive" : "text-market-negative";

  // 숫자 포맷팅
  const formatValue = (val: number, decimals: number = 2) => {
    if (val < 1) {
      return val.toFixed(decimals);
    }
    if (val >= 1000) {
      return val.toLocaleString("ko-KR", { maximumFractionDigits: 0 });
    }
    return val.toLocaleString("ko-KR", { maximumFractionDigits: decimals });
  };

  return (
    <>
      <Card className="w-[280px] hover:shadow-lg transition-shadow">
        {/* 제목과 정보 버튼을 상단에 배치 */}
        <div className="flex items-start justify-between mb-3">
          <h3 className="text-base font-semibold text-foreground flex-1">{title}</h3>
          {description && (
            <Popover
              content={
                <div className="max-w-xs">
                  <p className="whitespace-pre-line text-sm">{description}</p>
                </div>
              }
              trigger="hover"
              placement="top"
            >
              <button
                className="flex-shrink-0 ml-2 p-1 rounded hover:bg-muted transition-colors"
                onClick={(e) => {
                  e.stopPropagation();
                  e.preventDefault();
                }}
              >
                <Info className="h-3 w-3 text-muted-foreground" />
              </button>
            </Popover>
          )}
        </div>
        
        {/* 현재가와 변화량/등락률을 한 행에 배치 */}
        <div className="flex items-center justify-between gap-4">
          {/* 현재가/환율 */}
          <div className="flex items-baseline gap-1 flex-shrink-0">
            <span className={`text-2xl font-bold ${priceColor}`}>
              {formatValue(value, 3)}
            </span>
            {data.currency && (
              <span className="text-xs text-muted-foreground font-medium ml-1">{data.currency}</span>
            )}
          </div>
          
          {/* 변화량과 등락율 */}
          <div className="flex items-center gap-2 flex-shrink-0">
            {isPositive ? (
              <ArrowUp className="h-4 w-4 text-market-positive" />
            ) : (
              <ArrowDown className="h-4 w-4 text-market-negative" />
            )}
            <div className="flex flex-col items-end gap-0.5">
              <span className={`text-sm font-semibold ${changeColor}`}>
                {isPositive ? "+" : ""}{formatValue(Math.abs(change), 3)}
              </span>
              <span className={`text-xs font-medium ${changeColor}`}>
                {isPositive ? "+" : ""}{changeRate.toFixed(2)}%
              </span>
            </div>
          </div>
        </div>
      </Card>
    </>
  );
}
