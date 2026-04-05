// frontend/src/features/fs/components/charts/EquityCompositionChart.tsx
import { 
  Bar, 
  ComposedChart, 
  CartesianGrid, 
  Legend, 
  Line, 
  ReferenceLine, // 0 기준선 추가를 위해 import
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { EquityCompositionData } from '../../types/fs';
import { formatCurrency } from '../../utils';
import { ChartInfoButton } from './ChartInfoButton';

interface EquityCompositionChartProps {
  data: EquityCompositionData;
}

export function EquityCompositionChart({ data }: EquityCompositionChartProps) {
  if (!data || !data.labels || data.labels.length === 0) {
    return (
      <div className="wj-card p-4 flex items-center justify-center h-[300px] text-muted-foreground">
        데이터가 없습니다.
      </div>
    );
  }

  const chartData = data.labels.map((label, index) => ({
    label,
    total_equity: data.total_equity?.[index] ?? null,
    capital_stock: data.capital_stock?.[index] ?? null,
    capital_surplus: data.capital_surplus?.[index] ?? null,
    retained_earnings: data.retained_earnings?.[index] ?? null,
    other_capital: data.other_capital?.[index] ?? null,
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
    total_equity: { label: '지배주주 자본총계', color: getChartColor('--chart-green-alt', '#81c784') },
    capital_stock: { label: '자본금', color: getChartColor('--chart-gray', '#aaaaaa') },
    capital_surplus: { label: '자본잉여금', color: getChartColor('--chart-lime', '#ffeb3b') },
    retained_earnings: { label: '이익잉여금', color: getChartColor('--chart-red', '#ef5350') },
    other_capital: { label: '기타자본항목', color: getChartColor('--chart-blue', '#42a5f5') },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">자본의 구성</h4>
      </div>
      <ChartInfoButton
        title="자본의 구성"
        description={`이 차트는 기업의 자본 구성을 보여줍니다.

• 자본금: 주주들이 납입한 주식 발행 자본입니다.
• 자본잉여금: 주식 발행 시 자본금을 초과하여 받은 금액입니다.
• 이익잉여금: 기업이 벌어들인 이익 중 배당하지 않고 적립한 금액입니다. 기업의 성장 동력이 됩니다.
• 기타자본항목: 기타 포괄손익 등으로 인한 자본 변동입니다.

• 지배주주 자본총계: 위 항목들의 합계로, 주주가 실제로 소유하는 자본입니다.

이익잉여금이 지속적으로 증가하면 기업이 안정적으로 성장하고 있다는 의미입니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart 
            data={chartData} 
            stackOffset="sign"
            margin={{ top: 20, right: 20, left: 20, bottom: 5 }}
          >
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            
            <YAxis 
              tickFormatter={(value: number) => formatCurrency(value)} 
              // domain은 auto로 두면 음수 값에 맞춰 자동으로 0 기준선이 잡힙니다.
            />
            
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

            {/* 0 기준선 명확하게 표시 */}
            <ReferenceLine y={0} stroke="var(--wj-gray-500)" strokeOpacity={0.5} />
            
            {/* ⭐️ [핵심 수정 2] 모든 Bar의 stackId를 "a"로 통일 */}
            <Bar dataKey="capital_stock" stackId="a" fill={chartConfig.capital_stock.color} name={chartConfig.capital_stock.label} barSize={20} />
            <Bar dataKey="capital_surplus" stackId="a" fill={chartConfig.capital_surplus.color} name={chartConfig.capital_surplus.label} barSize={20} />
            <Bar dataKey="retained_earnings" stackId="a" fill={chartConfig.retained_earnings.color} name={chartConfig.retained_earnings.label} barSize={20} radius={[4, 4, 0, 0]} />
            
            {/* 기타자본항목(음수 가능성 높음)도 같은 stackId 사용 */}
            {/* stackOffset="sign" 덕분에 음수면 알아서 아래로 내려갑니다 */}
            <Bar 
              dataKey="other_capital" 
              stackId="a" 
              fill={chartConfig.other_capital.color} 
              name={chartConfig.other_capital.label} 
              barSize={20}
              // 음수일 때 막대 끝이 둥글게 보이도록 처리 (데이터 값에 따라 동적 적용은 어려우므로 기본값 설정)
              radius={[0, 0, 4, 4]} 
            />
            
            <Line 
              type="monotone" 
              dataKey="total_equity" 
              stroke={chartConfig.total_equity.color} 
              name={chartConfig.total_equity.label} 
              strokeWidth={2} 
              dot={false} 
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}