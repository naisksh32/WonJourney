import { Card, Button, Select, Popover } from "antd";
import { Loader2, TrendingUp, Info } from "lucide-react";
import type { RebalancingPeriod } from "@/features/portfolio/types/backtest";

interface BacktestSettingsProps {
  years: number;
  rebalancingPeriod: RebalancingPeriod;
  loading: boolean;
  onYearsChange: (years: number) => void;
  onRebalancingPeriodChange: (period: RebalancingPeriod) => void;
  onRunBacktest: () => void;
}

export function BacktestSettings({
  years,
  rebalancingPeriod,
  loading,
  onYearsChange,
  onRebalancingPeriodChange,
  onRunBacktest,
}: BacktestSettingsProps) {
  return (
    <Card className="p-6 mb-8 relative overflow-hidden">
      {loading && (
        <div className="absolute inset-0 bg-background/80 backdrop-blur-sm flex items-center justify-center z-50 rounded-lg">
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-main)]" />
            <p className="text-sm font-medium">백테스팅 진행 중...</p>
          </div>
        </div>
      )}
      <div className="flex items-center gap-2 mb-4">
        <h3 className="text-lg font-semibold">백테스팅 설정</h3>
        <Popover
          content={
            <div className="max-w-xs">
              <p className="mb-2">백테스팅은 투자 전략을 과거 주가 데이터에 적용해 실제로 효과가 있었는지 확인해보는 과정입니다.</p>
              <p>이를 통해 미래 투자에 도움이 될 만한 전략인지 미리 검증해볼 수 있습니다.</p>
            </div>
          }
          trigger="hover"
          placement="top"
        >
          <button className="p-1 rounded hover:bg-muted transition-colors">
            <Info className="h-4 w-4 text-muted-foreground" />
          </button>
        </Popover>
      </div>
      <div className="space-y-4">
        <div className="flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium w-20">기간:</label>
            <Select
              value={years.toString()}
              onChange={(value) => onYearsChange(parseInt(value))}
              style={{ width: 128 }}
            >
              <Select.Option value="0">없음</Select.Option>
              {[1, 2, 3, 4, 5, 6, 7].map((year) => (
                <Select.Option key={year} value={year.toString()}>
                  {year}년
                </Select.Option>
              ))}
            </Select>
          </div>

          <div className="flex items-center gap-2 justify-between">
            <div className="flex items-center gap-2">
              <label className="text-sm font-medium w-20">리밸런싱:</label>
              <Select
                value={rebalancingPeriod}
                onChange={(value) => onRebalancingPeriodChange(value as RebalancingPeriod)}
                style={{ width: 128 }}
              >
                <Select.Option value="none">없음</Select.Option>
                <Select.Option value="monthly">매 월</Select.Option>
                <Select.Option value="quarterly">매 분기</Select.Option>
                <Select.Option value="yearly">매 년</Select.Option>
              </Select>
            </div>
            <Button onClick={onRunBacktest} disabled={loading}>
              {loading ? "백테스팅 실행 중..." : "백테스팅 실행"}
            </Button>
          </div>
        </div>
      </div>
    </Card>
  );
}

