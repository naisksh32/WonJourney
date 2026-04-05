// frontend/src/features/fs/components/charts/GrowthChart.tsx
import { 
  ComposedChart, 
  Line, 
  CartesianGrid, 
  Legend, 
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { GrowthData } from '../../types/fs';
import { ChartInfoButton } from './ChartInfoButton';

interface GrowthChartProps {
  data: GrowthData;
}

export function GrowthChart({ data }: GrowthChartProps) {
  // 데이터 방어 로직
  if (!data || !data.labels || data.labels.length === 0) {
    return (
      <div className="wj-card p-4 flex items-center justify-center h-[300px] text-muted-foreground">
        데이터가 없습니다.
      </div>
    );
  }

  const chartData = data.labels.map((label, index) => ({
    // ⭐️ [수정] 'ANNUAL' -> 'Q4'로 변경
    label: label.replace('ANNUAL', 'Q4'),
    yoy_revenue_growth: data.yoy_revenue_growth?.[index] ?? null,
    yoy_op_income_growth: data.yoy_op_income_growth?.[index] ?? null,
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
    yoy_revenue_growth: {
      label: '매출액증가율(YoY)',
      color: getChartColor('--chart-blue', '#42a5f5'),
    },
    yoy_op_income_growth: {
      label: '영업이익증가율(YoY)',
      color: getChartColor('--chart-red', '#ef5350'),
    },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">성장성 지표 (YoY)</h4>
      </div>
      <ChartInfoButton
        title="성장성 지표 (YoY)"
        description={`이 차트는 전년 대비(Year-over-Year) 성장률을 보여줍니다.

• 매출액 증가율(YoY): 전년 동기 대비 매출액의 증가율입니다. 높을수록 성장세가 좋습니다.
• 영업이익 증가율(YoY): 전년 동기 대비 영업이익의 증가율입니다. 매출 증가율보다 높으면 수익성이 개선되고 있음을 의미합니다.

양의 값은 성장을, 음의 값은 감소를 나타냅니다. 두 지표가 모두 상승 추세를 보이면 기업의 성장성이 좋다고 볼 수 있습니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 20, right: 20, left: 20, bottom: 5 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            
            {/* Y축 (왼쪽): 매출액 증가율용 */}
            <YAxis 
              yAxisId="left" 
              tickFormatter={(value: number) => `${value.toFixed(0)}%`} 
            />
            {/* Y축 (오른쪽): 영업이익 증가율용 */}
            <YAxis 
              yAxisId="right" 
              orientation="right" 
              tickFormatter={(value: number) => `${value.toFixed(0)}%`} 
            />
            
            {/* 커스텀 툴팁 */}
            <Tooltip 
              cursor={false} 
              content={({ active, payload, label }) => {
                if (!active || !payload || !payload.length) return null;
                return (
                  <div className="rounded-lg border bg-surface border-[var(--border)] p-2 shadow-sm">
                    <div className="text-sm font-bold text-foreground mb-2">
                      {label}
                    </div>
                    <div className="flex flex-col gap-1">
                      {payload.map((entry: any, index: number) => (
                        <div key={index} className="flex items-center gap-2 min-w-[80px]">
                          <div 
                            className="h-3 w-3 rounded-[2px]" 
                            style={{ backgroundColor: entry.color || entry.stroke }} 
                          />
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
            
            <Legend />
            
            <Line 
              yAxisId="left" 
              type="monotone" 
              dataKey="yoy_revenue_growth" 
              stroke={chartConfig.yoy_revenue_growth.color} 
              name={chartConfig.yoy_revenue_growth.label} 
              strokeWidth={2} 
              dot={false} 
            />
            <Line 
              yAxisId="right" 
              type="monotone" 
              dataKey="yoy_op_income_growth" 
              stroke={chartConfig.yoy_op_income_growth.color} 
              name={chartConfig.yoy_op_income_growth.label} 
              strokeWidth={2} 
              dot={false} 
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}