import { 
  Bar, 
  ComposedChart, 
  CartesianGrid, 
  Legend, 
  Line, 
  ResponsiveContainer, 
  Tooltip, 
  XAxis, 
  YAxis 
} from 'recharts';
import { QuarterlyData } from '../../types/fs';
import { ChartInfoButton } from './ChartInfoButton';

// ⭐️ [수정] 숫자 포맷팅 함수: '조', '억' 단위 자동 변환
const formatCurrency = (value: number | null | undefined) => {
  if (value === null || value === undefined) return '-';
  if (value === 0) return '0';

  const absValue = Math.abs(value);

  // 1조 이상인 경우 (예: 49.78조)
  if (absValue >= 1000000000000) {
    return `${(value / 1000000000000).toLocaleString('ko-KR', { maximumFractionDigits: 2 })}조`;
  }
  // 1억 이상인 경우 (예: 5,432억)
  if (absValue >= 100000000) {
    return `${(value / 100000000).toLocaleString('ko-KR', { maximumFractionDigits: 1 })}억`;
  }
  
  // 그 외 (천 단위 콤마)
  return value.toLocaleString('ko-KR');
};

interface QuarterlyChartProps {
  data: QuarterlyData;
}

export function QuarterlyChart({ data }: QuarterlyChartProps) {
  // 데이터가 없거나 라벨이 없는 경우 렌더링하지 않음
  if (!data || !data.labels || data.labels.length === 0) {
    return null; 
  }

  // 차트 데이터 매핑
  const chartData = data.labels.map((label, index) => ({
    label,
    revenue: data.revenue?.[index] ?? null,
    op_income: data.op_income?.[index] ?? null,
    sga: data.sga?.[index] ?? null,
    cogs: data.cogs?.[index] ?? null,
    net_income: data.net_income?.[index] ?? null,
    interest_exp: data.interest_exp?.[index] ?? null,
  }));

  // CSS 변수에서 색상 가져오기
  const getChartColor = (varName: string, fallback: string): string => {
    if (typeof window !== 'undefined') {
      const value = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
      return value || fallback;
    }
    return fallback;
  };

  // 차트 설정 (색상 및 라벨)
  const chartConfig = {
    revenue: { label: '매출액', color: getChartColor('--chart-purple', '#ba68c8') },
    op_income: { label: '영업이익', color: getChartColor('--chart-pink', '#f48fb1') },
    sga: { label: '판매관리비', color: getChartColor('--chart-light-blue', '#90caf9') },
    cogs: { label: '매출원가', color: getChartColor('--chart-green', '#a5d6a7') },
  };

  return (
    <div className="wj-card p-4 relative">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-md font-semibold">분기별 주요 손익</h4>
      </div>
      <ChartInfoButton
        title="분기별 주요 손익"
        description={`이 차트는 기업의 분기별 주요 손익 항목을 보여줍니다.

• 매출액: 기업이 판매를 통해 얻은 총 수익입니다.
• 영업이익: 매출액에서 매출원가와 판매관리비를 뺀 순수한 영업 활동으로 얻은 이익입니다.
• 판매관리비: 제품 판매와 경영 활동에 필요한 비용입니다.
• 매출원가: 제품을 생산하거나 구매하는데 드는 직접 비용입니다.

차트에서 막대 그래프는 매출원가, 판매관리비, 영업이익이 쌓여서 구성되며, 선 그래프는 매출액을 나타냅니다.`}
      />
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={chartData} margin={{ top: 20, right: 20, left: 20, bottom: 5 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            <YAxis yAxisId="left" tickFormatter={(value: number) => formatCurrency(value)} />
            
            {/* 툴팁: 달력 아이콘 제거, 항목 이름 제거 -> 오직 색상과 값만 표시 */}
            <Tooltip 
              cursor={false} 
              content={({ active, payload, label }) => {
                if (!active || !payload || !payload.length) return null;
                return (
                  <div className="rounded-lg border bg-surface border-[var(--border)] p-2 shadow-sm">
                    {/* 상단 날짜 (라벨) */}
                    <div className="mb-2 text-sm font-bold text-foreground">
                      {label}
                    </div>
                    
                    {/* 데이터 리스트 */}
                    <div className="flex flex-col gap-1">
                      {payload.map((entry: any, index: number) => (
                        <div key={index} className="flex items-center gap-2">
                          {/* 1. 색상 박스 */}
                          <div 
                            className="h-3 w-3 shrink-0 rounded-[2px]" 
                            style={{ backgroundColor: entry.color || entry.fill }} 
                          />
                          {/* 2. 값 (항목 이름 없이 숫자만 표시) */}
                          <span className="text-sm font-medium text-foreground">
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
            
            {/* 막대 그래프들 (쌓이는 순서: 원가 -> 판관비 -> 영업이익) */}
            <Bar yAxisId="left" dataKey="cogs" stackId="a" fill={chartConfig.cogs.color} name={chartConfig.cogs.label} />
            <Bar yAxisId="left" dataKey="sga" stackId="a" fill={chartConfig.sga.color} name={chartConfig.sga.label} />
            <Bar yAxisId="left" dataKey="op_income" stackId="a" fill={chartConfig.op_income.color} name={chartConfig.op_income.label} />
            
            {/* 선 그래프 (매출액) */}
            <Line yAxisId="left" type="monotone" dataKey="revenue" stroke={chartConfig.revenue.color} name={chartConfig.revenue.label} strokeWidth={2} dot={false} />
          
          </ComposedChart> 
      </ResponsiveContainer>
    </div>
  );
}