// frontend/src/features/fs/components/charts/NetIncomeChart.tsx
import { 
  Bar, 
  ComposedChart, // 1️⃣ BarChart 대신 ComposedChart 사용 (일관성)
  CartesianGrid, 
  Legend, 
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { NetIncomeData } from '../../types/fs';
import { formatCurrency } from '../../utils';
import { ChartInfoButton } from './ChartInfoButton';

interface NetIncomeChartProps {
  data: NetIncomeData;
}

export function NetIncomeChart({ data }: NetIncomeChartProps) {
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
    net_income: data.net_income?.[index] ?? null,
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
    net_income: {
      label: '당기순이익',
      color: getChartColor('--chart-light-green-alt', '#4caf50'),
    },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">분기별 당기순이익</h4>
      </div>
      <ChartInfoButton
        title="분기별 당기순이익"
        description={`이 차트는 분기별 당기순이익 추이를 보여줍니다.

• 당기순이익: 영업이익에서 이자비용, 세금 등을 모두 제외한 최종 순이익입니다. 주주에게 배당 가능한 실제 이익을 의미합니다.

양수이면 흑자, 음수이면 적자를 의미합니다. 지속적으로 증가하는 추세를 보이면 기업의 수익성이 안정적이라고 볼 수 있습니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 20, right: 20, left: 20, bottom: 5 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            
            <YAxis tickFormatter={(value: number) => formatCurrency(value)} />
            
            {/* 3️⃣ 커스텀 툴팁: [색상] [금액] 만 표시 */}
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
                            style={{ backgroundColor: entry.color || entry.fill }} 
                          />
                          <span className="text-sm font-medium text-foreground ml-auto">
                            {formatCurrency(Number(entry.value))}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              }}
            />
            
            <Legend />
            
            {/* 막대 그래프 */}
            <Bar 
              dataKey="net_income" 
              fill={chartConfig.net_income.color} 
              name={chartConfig.net_income.label} 
              radius={[4, 4, 0, 0]} 
              barSize={20}
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}