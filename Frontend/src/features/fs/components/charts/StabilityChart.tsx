// frontend/src/features/fs/components/charts/StabilityChart.tsx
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
import { StabilityData } from '../../types/fs';
import { ChartInfoButton } from './ChartInfoButton';

interface StabilityChartProps {
  data: StabilityData;
}

export function StabilityChart({ data }: StabilityChartProps) {
  // 데이터 방어 로직
  if (!data || !data.labels || data.labels.length === 0) {
    return (
      <div className="wj-card p-4 flex items-center justify-center h-[300px] text-muted-foreground">
        데이터가 없습니다.
      </div>
    );
  }

  const chartData = data.labels.map((label, index) => ({
    // ⭐️ [수정] 'ANNUAL' 문자열을 'Q4'로 변경하여 표시
    label: label.replace('ANNUAL', 'Q4'), 
    debt_ratio: data.debt_ratio?.[index] ?? null,
    current_ratio: data.current_ratio?.[index] ?? null,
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
    debt_ratio: {
      label: '부채비율',
      color: getChartColor('--chart-orange-alt', '#ffa726'),
    },
    current_ratio: {
      label: '유동비율',
      color: getChartColor('--chart-green-alt2', '#66bb6a'),
    },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">안정성 지표</h4>
      </div>
      <ChartInfoButton
        title="안정성 지표"
        description={`이 차트는 기업의 재무 안정성을 평가하는 지표를 보여줍니다.

• 부채비율: 총자본 대비 총부채의 비율입니다.
  계산식: (총부채 ÷ 총자본) × 100
  - 100% 미만: 자본이 부채보다 많아 안정적입니다.
  - 200% 이상: 부채가 많아 위험할 수 있습니다.

• 유동비율: 단기 부채 대비 단기 자산의 비율입니다.
  계산식: (유동자산 ÷ 유동부채) × 100
  - 100% 이상: 단기 부채를 상환할 수 있는 능력이 있습니다.
  - 200% 이상: 여유가 있는 안정적인 상태입니다.

두 지표가 모두 적정 수준을 유지하면 재무 안정성이 좋다고 볼 수 있습니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 20, right: 20, left: 20, bottom: 5 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            
            {/* Y축 (왼쪽): 부채비율 */}
            <YAxis 
              yAxisId="left" 
              tickFormatter={(value: number) => `${value.toFixed(0)}%`} 
            />
            {/* Y축 (오른쪽): 유동비율 */}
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
            
            {/* 선 그래프들 */}
            <Line 
              yAxisId="left" 
              type="monotone" 
              dataKey="debt_ratio" 
              stroke={chartConfig.debt_ratio.color} 
              name={chartConfig.debt_ratio.label} 
              strokeWidth={2} 
              dot={false} 
            />
            <Line 
              yAxisId="right" 
              type="monotone" 
              dataKey="current_ratio" 
              stroke={chartConfig.current_ratio.color} 
              name={chartConfig.current_ratio.label} 
              strokeWidth={2} 
              dot={false} 
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}