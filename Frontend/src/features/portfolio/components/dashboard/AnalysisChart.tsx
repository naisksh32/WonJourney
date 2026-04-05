import type { PortfolioAsset } from "@/features/portfolio/types/portfolio";

interface AnalysisChartProps {
  assets: PortfolioAsset[];
  totalValue: number;
}

export function AnalysisChart({
  assets,
  totalValue,
}: AnalysisChartProps) {
  // 자산 유형별로 그룹화 및 세부 종목 포함
  const categoryMap: Record<string, { total: number; items: Array<{ name: string; amount: number; percent: number }> }> = {
    주식: { total: 0, items: [] },
    ETF: { total: 0, items: [] },
    채권: { total: 0, items: [] },
    현금: { total: 0, items: [] },
  };

  assets.forEach((asset) => {
    const amount = asset.amount || asset.purchase_price * asset.quantity;
    const name = asset.asset_name || "알 수 없음";
    const percent = totalValue > 0 ? (amount / totalValue) * 100 : 0;

    if (asset.asset_type === "ST") {
      categoryMap.주식.total += amount;
      categoryMap.주식.items.push({ name, amount, percent });
    } else if (asset.asset_type === "EF") {
      categoryMap.ETF.total += amount;
      categoryMap.ETF.items.push({ name, amount, percent });
    } else if (asset.asset_type === "BD") {
      categoryMap.채권.total += amount;
      categoryMap.채권.items.push({ name, amount, percent });
    } else if (asset.asset_type === "CH") {
      categoryMap.현금.total += amount;
      categoryMap.현금.items.push({ name, amount, percent });
    }
  });

  // 차트 데이터 준비 (자산 유형별)
  const categoryData = Object.entries(categoryMap)
    .filter(([_, data]) => data.total > 0)
    .map(([name, data]) => ({
      name,
      value: totalValue > 0 ? (data.total / totalValue) * 100 : 0,
      amount: data.total,
      items: data.items.sort((a, b) => b.amount - a.amount), // 금액 높은 순 정렬
    }))
    .sort((a, b) => b.value - a.value); // 비율 높은 순으로 정렬

  const colors: Record<string, string> = {
    주식: "var(--wj-blue)",
    ETF: "#3b82f6",
    채권: "var(--wj-green)",
    현금: "var(--wj-indigo)",
  };

  if (categoryData.length === 0) {
    return (
      <div className="p-3">
        <div className="h-[300px] flex items-center justify-center text-muted-foreground text-sm">
          자산이 없습니다
        </div>
      </div>
    );
  }

  return (
    <div className="p-3 overflow-hidden">

      <div className="grid grid-cols-2 gap-2">
          {categoryData.map((category) => {
            const categoryPercent = category.value;

            return (
              <div key={category.name} className="border border-[var(--border)] rounded overflow-hidden flex flex-col bg-[var(--surface)]">
                {/* 카테고리 헤더 */}
                <div className="flex items-center justify-between p-2 bg-[var(--muted)] border-b border-[var(--border)]">
                  <div className="flex items-center gap-2">
                    <div
                      className="w-3 h-3 rounded"
                      style={{ backgroundColor: colors[category.name] || "var(--muted-foreground)" }}
                    />
                    <span className="text-sm font-semibold text-foreground">{category.name}</span>
                    <span className="text-xs text-muted-foreground">
                      ({category.items.length})
                    </span>
                  </div>
                  <div className="text-right min-w-[70px]">
                    <div className="text-xs text-muted-foreground">비중</div>
                    <div className="text-sm font-semibold text-foreground">{categoryPercent.toFixed(1)}%</div>
                  </div>
                </div>

                {/* 세부 종목 목록 */}
                <div className="p-2 space-y-1 bg-[var(--surface)] border-t flex-1 overflow-y-auto max-h-[300px]">
                  {category.items.map((item, idx) => (
                    <div
                      key={`${category.name}-${idx}`}
                      className="flex items-center justify-between p-1.5 hover:bg-[var(--muted)] rounded transition-colors"
                      style={{
                        backgroundColor: idx % 2 === 0 ? "var(--surface)" : "var(--muted)",
                      }}
                    >
                      <div className="flex items-center gap-2">
                        <div
                          className="w-2 h-2 rounded"
                          style={{
                            backgroundColor: colors[category.name] || "var(--muted-foreground)",
                            opacity: 0.6,
                          }}
                        />
                        <span className="text-xs font-medium truncate text-foreground">{item.name}</span>
                      </div>
                      <div className="flex items-center gap-4">
                        <div className="text-right">
                          <div className="text-xs text-muted-foreground">금액</div>
                          <div className="text-xs font-semibold text-foreground">
                            ₩{item.amount.toLocaleString("ko-KR")}
                          </div>
                        </div>
                        <div className="text-right min-w-[60px]">
                          <div className="text-xs text-muted-foreground">비중</div>
                          <div className="text-xs font-semibold text-foreground">{item.percent.toFixed(2)}%</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                {/* 총 금액 (최하단) */}
                <div className="p-2 bg-[var(--muted)] border-t border-[var(--border)]">
                  <div className="text-right">
                    <div className="text-xs text-muted-foreground">총 금액</div>
                    <div className="text-sm font-semibold text-foreground">
                      ₩{category.amount.toLocaleString("ko-KR")}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
      </div>
    </div>
  );
}

