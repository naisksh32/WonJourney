// frontend/src/features/fs/components/charts/IcrChart.tsx
import { 
  ComposedChart, // 1️⃣ LineChart 대신 ComposedChart 사용
  Line, 
  ReferenceLine, // 2️⃣ 기준선(1배) 추가를 위해 import
  CartesianGrid, 
  Legend, 
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { IcrData } from '../../types/fs';
import { ChartInfoButton } from './ChartInfoButton';

interface IcrChartProps {
  data: IcrData;
}

export function IcrChart({ data }: IcrChartProps) {
  // 데이터 방어 로직
  if (!data || !data.labels || data.labels.length === 0) {
    return (
      <div className="wj-card p-4 flex items-center justify-center h-[300px] text-muted-foreground">
        데이터가 없습니다.
      </div>
    );
  }

  const chartData = data.labels.map((label, index) => ({
    label,
    icr_ratio: data.icr_ratio?.[index] ?? null,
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
    icr_ratio: {
      label: '이자보상배율 (ICR)',
      color: getChartColor('--chart-sky-blue', '#29b6f6'),
    },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">이자보상배율 (ICR)</h4>
      </div>
      <ChartInfoButton
        title="이자보상배율 (ICR)"
        description={`이 차트는 이자보상배율(Interest Coverage Ratio)을 보여줍니다.

• 이자보상배율(ICR): 영업이익이 이자비용을 몇 배나 감당할 수 있는지를 나타내는 지표입니다.
  계산식: 영업이익 ÷ 이자비용

• 1배 미만: 영업이익으로 이자비용을 감당하기 어려운 위험 상태입니다.
• 1배 이상: 이자비용을 감당할 수 있는 안정적인 상태입니다.
• 3배 이상: 여유가 있는 우량 기업으로 볼 수 있습니다.

차트의 빨간색 점선(1배)은 위험 기준선을 나타냅니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 20, right: 20, left: 20, bottom: 5 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            
            {/* Y축: '배' 단위 표시 */}
            <YAxis tickFormatter={(value: number) => `${value.toFixed(1)}배`} />
            
            {/* 4️⃣ 커스텀 툴팁: [색상] [값(배)] 만 표시 */}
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
                            {/* '배' 단위 추가 */}
                            {Number(entry.value).toFixed(2)}배
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              }}
            />
            
            <Legend />

            {/* 5️⃣ 위험 기준선 (ICR < 1) 추가 */}
            <ReferenceLine 
              y={1} 
              stroke="#ef5350" 
              strokeDasharray="3 3" 
              label={{ value: "위험(1배)", position: "insideBottomRight", fill: "#ef5350", fontSize: 12 }} 
            />

            <Line 
              type="monotone" 
              dataKey="icr_ratio" 
              stroke={chartConfig.icr_ratio.color} 
              name={chartConfig.icr_ratio.label} 
              strokeWidth={3} 
              dot={false} 
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}