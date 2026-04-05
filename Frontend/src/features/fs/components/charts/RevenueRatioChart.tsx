// frontend/src/features/fs/components/charts/RevenueRatioChart.tsx
import { 
  Bar, 
  ComposedChart, 
  Line, 
  ReferenceLine,
  CartesianGrid, 
  Legend, 
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { RevenueRatioData } from '../../types/fs';
import { ChartInfoButton } from './ChartInfoButton';

interface RevenueRatioChartProps {
  data: RevenueRatioData;
}

export function RevenueRatioChart({ data }: RevenueRatioChartProps) {
  if (!data || !data.labels || data.labels.length === 0) {
    return (
      <div className="wj-card p-4 flex items-center justify-center h-[300px] text-muted-foreground">
        데이터가 없습니다.
      </div>
    );
  }

  const chartData = data.labels.map((label, index) => ({
    label,
    cogs_ratio: data.cogs_ratio?.[index] ?? 0,
    sga_ratio: data.sga_ratio?.[index] ?? 0,
    op_income_ratio: data.op_income_ratio?.[index] ?? 0,
  }));

  // CSS 변수에서 색상 가져오기
  const getChartColor = (varName: string, fallback: string): string => {
    if (typeof window !== 'undefined') {
      const value = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
      return value || fallback;
    }
    return fallback;
  };

  const chartConfig = {
    cogs_ratio: { label: '매출원가율', color: getChartColor('--chart-green', '#a5d6a7') }, 
    sga_ratio: { label: '판매관리비율', color: getChartColor('--chart-light-blue', '#90caf9') },    
    op_income_ratio: { label: '영업이익률', color: getChartColor('--chart-pink', '#f48fb1') }, 
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">매출 구성비중 (비용 vs 이익)</h4>
      </div>
      <ChartInfoButton
        title="매출 구성비중 (비용 vs 이익)"
        description={`이 차트는 매출액 대비 비용과 이익의 비율을 보여줍니다.

• 매출원가율: 매출액 대비 매출원가의 비율입니다. 낮을수록 좋습니다.
• 판매관리비율: 매출액 대비 판매관리비의 비율입니다. 낮을수록 효율적입니다.
• 영업이익률: 매출액 대비 영업이익의 비율입니다. 높을수록 수익성이 좋습니다.

차트에서 100% 기준선은 매출액을 의미하며, 막대 그래프는 비용 비율을, 선 그래프는 영업이익률을 나타냅니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 20, right: 20, left: 20, bottom: 5 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            
            <YAxis tickFormatter={(value: number) => `${value.toFixed(0)}%`} />
            
            {/* ⭐️ [수정 핵심] 커스텀 툴팁 구현 */}
            <Tooltip 
              cursor={false} 
              content={({ active, payload, label }) => {
                if (!active || !payload || !payload.length) return null;
                return (
                  // shadcn/ui 스타일을 흉내 낸 커스텀 툴팁 박스
                  <div className="rounded-lg border bg-surface border-[var(--border)] p-2 shadow-sm">
                    {/* 날짜(라벨) 표시 */}
                    <div className="text-sm font-bold text-foreground mb-2">
                      {label}
                    </div>
                    {/* 데이터 항목 리스트 */}
                    <div className="flex flex-col gap-1">
                      {/* payload 순서대로 렌더링 (Recharts가 보내주는 데이터) */}
                      {payload.map((entry: any, index: number) => (
                        <div key={index} className="flex items-center gap-2 min-w-[80px]">
                          {/* 1. 색상 박스 (라인 색상 따라감) */}
                          <div 
                            className="h-3 w-3 rounded-[2px]" 
                            style={{ backgroundColor: entry.color }} 
                          />
                          {/* 2. 값만 표시 (이름 제외) */}
                          <span className="text-sm font-medium text-foreground ml-auto">
                            {Number(entry.value).toFixed(2)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              }}
            />
            
            {/* 하단 범례(Legend)는 이름이 있어야 하므로 그대로 둡니다 */}
            <Legend />

            <ReferenceLine y={100} stroke="gray" strokeDasharray="3 3" label={{ value: "매출(100%)", position: "insideTopRight", fill: "gray", fontSize: 12 }} />

            <Bar dataKey="cogs_ratio" stackId="a" fill={chartConfig.cogs_ratio.color} name={chartConfig.cogs_ratio.label} />
            <Bar dataKey="sga_ratio" stackId="a" fill={chartConfig.sga_ratio.color} name={chartConfig.sga_ratio.label} />

            <Line 
              type="monotone" 
              dataKey="op_income_ratio" 
              stroke={chartConfig.op_income_ratio.color} 
              name={chartConfig.op_income_ratio.label} 
              strokeWidth={3}
              dot={false}
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}