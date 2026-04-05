// frontend/src/features/fs/components/charts/AssetCompositionChart.tsx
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
import { AssetCompositionData } from '../../types/fs';
import { formatCurrency } from '../../utils';
import { ChartInfoButton } from './ChartInfoButton';

interface AssetCompositionChartProps {
  data: AssetCompositionData;
}

export function AssetCompositionChart({ data }: AssetCompositionChartProps) {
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
    total_assets: data.total_assets?.[index] ?? null,
    current_assets: data.current_assets?.[index] ?? null,
    non_current_assets: data.non_current_assets?.[index] ?? null,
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
    total_assets: {
      label: '자산총계',
      color: getChartColor('--chart-pink', '#f48fb1'),
    },
    current_assets: {
      label: '유동자산',
      color: getChartColor('--chart-yellow', '#ffc107'),
    },
    non_current_assets: {
      label: '비유동자산',
      color: getChartColor('--chart-blue', '#42a5f5'),
    },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">자산의 구성</h4>
      </div>
      <ChartInfoButton
        title="자산의 구성"
        description={`이 차트는 기업의 자산 구성을 보여줍니다.

• 유동자산: 1년 이내에 현금화할 수 있는 자산입니다.
  예: 현금, 매출채권, 재고자산 등

• 비유동자산: 1년 이상 보유하는 장기 자산입니다.
  예: 토지, 건물, 기계장치, 무형자산 등

• 자산총계: 유동자산과 비유동자산의 합계입니다.

유동자산 비율이 높으면 유동성이 좋고, 비유동자산 비율이 높으면 장기 투자나 설비가 많은 기업입니다.`}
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
            
            {/* 막대 그래프: 유동자산 + 비유동자산 = 자산총계이므로 스택으로 쌓음 */}
            <Bar dataKey="non_current_assets" stackId="a" fill={chartConfig.non_current_assets.color} name={chartConfig.non_current_assets.label} radius={[0, 0, 4, 4]} />
            <Bar dataKey="current_assets" stackId="a" fill={chartConfig.current_assets.color} name={chartConfig.current_assets.label} radius={[4, 4, 0, 0]} />
            
            {/* 선 그래프: 자산총계 (스택의 꼭대기와 일치할 것임) */}
            <Line 
              type="monotone" 
              dataKey="total_assets" 
              stroke={chartConfig.total_assets.color} 
              name={chartConfig.total_assets.label} 
              strokeWidth={2} 
              dot={false} 
            />
          </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}