import { Card, Button, Skeleton } from "antd";
import { Loader2, BarChart3 } from "lucide-react";
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

const COLORS = {
  주식: "var(--wj-blue)",
  ETF: "var(--wj-blue)",
  채권: "var(--wj-green)",
  현금: "var(--wj-indigo)",
};

const CATEGORY_TO_CODE: Record<string, string[]> = {
  주식: ["ST", "EF"],
  ETF: ["EF"],
  채권: ["BD"],
  현금: ["CH"],
};

interface Asset {
  id: string;
  asset_name: string;
  asset_type: string;
  amount: number;
  [key: string]: any;
}

interface AllocationChartProps {
  assets: Asset[];
  selectedCategory?: "전체" | "주식" | "ETF" | "채권" | "현금";
  onCategoryChange?: (category: "전체" | "주식" | "ETF" | "채권" | "현금") => void;
  allocationData: { name: string; value: number }[];
  showDetailView?: boolean; // 상세 보기 기능 사용 여부
  isLoading?: boolean;
  onToggleAnalysisMode?: () => void; // 분석 모드 전환 함수
}

export function AllocationChart({
  assets,
  selectedCategory = "전체",
  onCategoryChange,
  allocationData,
  showDetailView = false,
  isLoading = false,
  onToggleAnalysisMode,
}: AllocationChartProps) {
  return (
    <Card className="p-8 wj-card">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-foreground">
          {selectedCategory === "전체"
            ? "자산 배분"
            : `${selectedCategory} 상세 구성`}
        </h3>
        {selectedCategory === "전체" && onToggleAnalysisMode ? (
          <Button 
            variant="outline" 
            size="sm" 
            className="flex items-center gap-2" 
            onClick={onToggleAnalysisMode}
          >
            <BarChart3 className="h-4 w-4" />
            분석
          </Button>
        ) : null}
      </div>

      {isLoading ? (
        <div className="h-[300px] flex flex-col items-center justify-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          <p className="text-sm text-muted-foreground">로딩 중...</p>
        </div>
      ) : (
        <>
          {/* 전체 PieChart */}
          {selectedCategory === "전체" && (
            <>
              {allocationData.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={allocationData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    outerRadius={100}
                    innerRadius={40}
                    dataKey="value"
                    label={({ name, percent }) =>
                      `${name} ${((percent ?? 0) * 100).toFixed(1)}%`
                    }
                    onClick={
                      showDetailView && onCategoryChange
                        ? (data: any) => {
                            console.log("클릭된 데이터:", data);
                            const categoryName = data?.name || data?.payload?.name;
                            if (categoryName) {
                              onCategoryChange(categoryName as "전체" | "주식" | "ETF" | "채권" | "현금");
                            }
                          }
                        : undefined
                    }
                    style={showDetailView ? { cursor: "pointer" } : undefined}
                  >
                    {allocationData.map((entry, idx) => (
                      <Cell
                        key={idx}
                        fill={COLORS[entry.name as keyof typeof COLORS]}
                      />
                    ))}
                  </Pie>

                  <Tooltip
                    formatter={(value) => `₩${value.toLocaleString("ko-KR")}`}
                  />
                </PieChart>
              </ResponsiveContainer>

              {/* 하단 범례 */}
              <div className="mt-4 space-y-2">
                {allocationData.map((entry, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div
                        className="w-3 h-3 rounded-full"
                        style={{ backgroundColor: COLORS[entry.name as keyof typeof COLORS] }}
                      />
                      <span className="text-sm">{entry.name}</span>
                    </div>
                    <span className="text-sm">
                      ₩{entry.value.toLocaleString("ko-KR")}
                    </span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="h-[300px] flex items-center justify-center text-muted-foreground">
              자산을 추가하면 배분 차트가 표시됩니다
            </div>
          )}
        </>
      )}

      {/* 상세 PieChart */}
      {showDetailView && selectedCategory !== "전체" && onCategoryChange && (
        <>
          <Button
            variant="outline"
            className="rounded-2xl mb-4"
            onClick={() => onCategoryChange("전체")}
          >
            전체 보기로 돌아가기
          </Button>

          {(() => {
            // 안전하게 카테고리 코드 가져오기
            const categoryCodes = CATEGORY_TO_CODE[selectedCategory];
            if (!categoryCodes) {
              return (
                <p className="text-muted-foreground mt-4">
                  상세 데이터를 불러올 수 없습니다.
                </p>
              );
            }

            const detailData = assets
              .filter((a) => categoryCodes.includes(a.asset_type))
              .map((a) => ({
                name: a.asset_name,
                value: a.amount,
              }));

            if (detailData.length === 0)
              return (
                <p className="text-muted-foreground mt-4">
                  상세 데이터가 없습니다.
                </p>
              );

            const total = detailData.reduce((s, d) => s + d.value, 0);

            return (
              <>
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie
                      data={detailData}
                      cx="50%"
                      cy="50%"
                      outerRadius={90}
                      innerRadius={50}
                      labelLine={false}
                      dataKey="value"
                      label={({ name, percent }) =>
                        `${name} ${((percent ?? 0) * 100).toFixed(1)}%`
                      }
                    >
                      {detailData.map((entry, index) => (
                        <Cell key={index} fill="var(--wj-blue)" />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(value) => `₩${value.toLocaleString("ko-KR")}`}
                    />
                  </PieChart>
                </ResponsiveContainer>

                {/* Breakdown */}
                <div className="mt-6 space-y-3">
                  {detailData.map((item) => {
                    const percent = (item.value / total) * 100;

                    return (
                      <div key={item.name}>
                        <div className="flex justify-between mb-1">
                          <span className="text-sm text-foreground">
                            {item.name}
                          </span>
                          <span className="text-sm text-muted-foreground">
                            {percent.toFixed(1)}%
                          </span>
                        </div>

                        <div className="h-3 rounded-full bg-wj-pastel-blue overflow-hidden">
                          <div
                            className="h-full bg-wj-blue transition-all duration-500"
                            style={{ width: `${percent}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </>
            );
          })()}
        </>
      )}
        </>
      )}
    </Card>
  );
}

