// frontend/src/features/fs/components/charts/LiabilitiesCompositionChart.tsx
import { 
  Bar, 
  ComposedChart, // 1️⃣ BarChart 대신 ComposedChart 사용
  CartesianGrid, 
  Legend, 
  Line, 
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { LiabilitiesCompositionData } from '../../types/fs';
import { formatCurrency } from '../../utils';
import { ChartInfoButton } from './ChartInfoButton';

interface LiabilitiesCompositionChartProps {
  data: LiabilitiesCompositionData;
}

export function LiabilitiesCompositionChart({ data }: LiabilitiesCompositionChartProps) {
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
    total_liabilities: data.total_liabilities?.[index] ?? null,
    current_liabilities: data.current_liabilities?.[index] ?? null,
    non_current_liabilities: data.non_current_liabilities?.[index] ?? null,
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
    total_liabilities: {
      label: '부채총계',
      color: getChartColor('--chart-orange', '#ffb74d'),
    },
    current_liabilities: {
      label: '유동부채',
      color: getChartColor('--chart-red', '#ef5350'),
    },
    non_current_liabilities: {
      label: '비유동부채',
      color: getChartColor('--chart-light-green', '#9ccc65'),
    },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">부채 현황</h4>
      </div>
      <ChartInfoButton
        title="부채 현황"
        description={`이 차트는 기업의 부채 구성을 보여줍니다.

• 유동부채: 1년 이내에 상환해야 하는 단기 부채입니다.
  예: 매입채무, 단기차입금, 유동성장기부채 등

• 비유동부채: 1년 이상 상환 기간이 있는 장기 부채입니다.
  예: 사채, 장기차입금, 퇴직급여충당부채 등

• 부채총계: 유동부채와 비유동부채의 합계입니다.

유동부채 비율이 높으면 단기 상환 부담이 크고, 비유동부채 비율이 높으면 장기적인 부채 구조를 가지고 있다는 의미입니다.`}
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
            
            {/* 막대 그래프: 유동부채 + 비유동부채 = 부채총계 (스택) */}
            <Bar dataKey="non_current_liabilities" stackId="a" fill={chartConfig.non_current_liabilities.color} name={chartConfig.non_current_liabilities.label} radius={[0, 0, 4, 4]} />
            <Bar dataKey="current_liabilities" stackId="a" fill={chartConfig.current_liabilities.color} name={chartConfig.current_liabilities.label} radius={[4, 4, 0, 0]} />
            
            {/* 선 그래프: 부채총계 */}
            <Line 
              type="monotone" 
              dataKey="total_liabilities" 
              stroke={chartConfig.total_liabilities.color} 
              name={chartConfig.total_liabilities.label} 
              strokeWidth={2} 
              dot={false} 
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}