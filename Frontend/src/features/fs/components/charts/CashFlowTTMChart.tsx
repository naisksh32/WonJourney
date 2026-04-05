  // frontend/src/features/fs/components/charts/CashFlowTTMChart.tsx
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
  import { CashFlowTTMData } from '../../types/fs';
  import { formatCurrency } from '../../utils';
  import { ChartInfoButton } from './ChartInfoButton';

  interface CashFlowTTMChartProps {
    data: CashFlowTTMData;
  }

  export function CashFlowTTMChart({ data }: CashFlowTTMChartProps) {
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
      fcf: data.fcf?.[index] ?? null,
      ocf: data.ocf?.[index] ?? null,
      icf: data.icf?.[index] ?? null,
      ffcf: data.ffcf?.[index] ?? null,
      capex: data.capex?.[index] ?? null,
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
      fcf: {
        label: 'FCF (잉여현금흐름)',
        color: getChartColor('--chart-blue', '#42a5f5'),
      },
      ocf: {
        label: '영업현금흐름(OCF)',
        color: getChartColor('--chart-pink', '#f48fb1'),
      },
      icf: {
        label: '투자현금흐름(ICF)',
        color: getChartColor('--chart-orange', '#ffb74d'),
      },
      ffcf: {
        label: '재무현금흐름(FFCF)',
        color: getChartColor('--chart-green', '#a5d6a7'),
      },
      capex: {
          label: 'CAPEX',
          color: getChartColor('--chart-yellow', '#ffc107'),
      }
    };

    return (
      <div className="wj-card p-4 relative">
        <div className="flex items-center justify-between mb-4">
          <h4 className="text-md font-semibold">현금흐름 (TTM)</h4>
        </div>
        <ChartInfoButton
          title="현금흐름 (TTM)"
          description={`이 차트는 최근 12개월(Trailing Twelve Months) 동안의 현금흐름을 보여줍니다.

• 영업현금흐름(OCF): 영업 활동으로 발생한 현금입니다. 기업의 핵심 수익 능력을 나타냅니다.
• 투자현금흐름(ICF): 설비 투자, 자산 매매 등 투자 활동으로 발생한 현금입니다.
• 재무현금흐름(FFCF): 차입, 상환, 배당 등 재무 활동으로 발생한 현금입니다.
• FCF(잉여현금흐름): 영업현금흐름에서 필수 투자비용을 뺀 실제로 사용 가능한 현금입니다.
  계산식: 영업현금흐름 - CAPEX(자본적지출)

FCF가 지속적으로 양수이면 기업이 안정적으로 현금을 창출하고 있다는 의미입니다.`}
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
              
              {/* FCF는 막대로 강조 */}
              <Bar dataKey="fcf" fill={chartConfig.fcf.color} name={chartConfig.fcf.label} radius={[4, 4, 0, 0]} barSize={20} />
              
              {/* 나머지 현금흐름은 선으로 추세 표시 */}
              <Line type="monotone" dataKey="ocf" stroke={chartConfig.ocf.color} name={chartConfig.ocf.label} strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="icf" stroke={chartConfig.icf.color} name={chartConfig.icf.label} strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="ffcf" stroke={chartConfig.ffcf.color} name={chartConfig.ffcf.label} strokeWidth={2} dot={false} />
              
            </ComposedChart>
        </ResponsiveContainer>
      </div>
    );
  }