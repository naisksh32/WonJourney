import { useState, useCallback, useRef, useMemo, useEffect } from "react";
import { Card, Alert, Empty } from "antd";
import {
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Legend,
  ReferenceLine,
  ReferenceArea,
} from "recharts";

interface BacktestChartProps {
  compareData?: any[];
  selectedPortfolioName?: string;
  comparePortfolioIds?: string[];
  portfolios?: any[];
  initialBudget?: number;
  dateRange?: { start: string; end: string };
  requestedYears?: number; // 사용자가 선택한 기간 (년)
  kospiMaxDrawdownPeriod?: { startDate: string; endDate: string } | null; // 코스피 최대 낙폭 구간
  predictionData?: any[] | { mean: any[]; scenarios: any[][] }; // 머신러닝 예측 데이터 (평균값 또는 {mean, scenarios})
  showPrediction?: boolean; // 예측 그래프 표시 여부
  excludedAssetsMessage?: string | null; // 제외된 자산 메시지
  // 분석 결과 관련 props
  backtestMetrics?: {
    finalKospi: number;
    finalPortfolio: number;
    kospiReturn: string;
    portfolioReturn: string;
    kospiMaxDrawdown: string;
    portfolioMaxDrawdown: string;
  } | null;
  selectedPortfolio?: {
    name: string;
    budget: number;
  };
  actualBudget?: number | null;
  calculateYearlyReturns?: {
    portfolio: { annualized: number; best: number; worst: number };
    kospi: { annualized: number; best: number; worst: number };
  } | null;
}

export function BacktestChart({
  compareData = [],
  selectedPortfolioName = "",
  comparePortfolioIds = [],
  portfolios = [],
  initialBudget = 0,
  dateRange,
  requestedYears,
  kospiMaxDrawdownPeriod,
  predictionData = [],
  showPrediction = false,
  excludedAssetsMessage,
  backtestMetrics,
  selectedPortfolio,
  actualBudget,
  calculateYearlyReturns,
}: BacktestChartProps) {
  // hoveredData 상태 제거 (리렌더링 방지)
  const hoveredDataRef = useRef<any>(null);

  // 데이터 메모이제이션 (백테스팅 실행 시 한 번만 처리)
  const safeCompareData = useMemo(() => {
    return Array.isArray(compareData) ? compareData : [];
  }, [compareData]);

  // 예측 데이터 처리 (평균값 추출)
  const meanPredictionData = useMemo(() => {
    if (!predictionData) return [];
    // predictionData가 객체인 경우 (mean, scenarios 포함)
    if (typeof predictionData === 'object' && 'mean' in predictionData) {
      return predictionData.mean || [];
    }
    // 배열인 경우 (기존 형식)
    return Array.isArray(predictionData) ? predictionData : [];
  }, [predictionData]);

  // 시나리오 데이터 추출
  const scenarioData = useMemo(() => {
    if (!predictionData || typeof predictionData !== 'object' || !('scenarios' in predictionData)) {
      return [];
    }
    return predictionData.scenarios || [];
  }, [predictionData]);

  // 백테스팅 데이터와 예측 데이터 결합 - 단순하게 뒤에 추가만
  const combinedChartData = useMemo(() => {
    if (!showPrediction || !meanPredictionData || meanPredictionData.length === 0) {
      return safeCompareData;
    }

    if (safeCompareData.length === 0) {
      return meanPredictionData;
    }

    // 백테스팅 마지막 포인트 확인
    const lastBacktestPoint = safeCompareData[safeCompareData.length - 1];
    const lastBacktestDate = lastBacktestPoint?.date; // YYYY-MM-DD 형식
    const lastBacktestValue = selectedPortfolioName ? lastBacktestPoint[selectedPortfolioName] : null;

    console.log("[BacktestChart] 데이터 결합 시작");
    console.log("[BacktestChart] 백테스팅 마지막 포인트:", {
      date: lastBacktestDate,
      value: lastBacktestValue,
      portfolioName: selectedPortfolioName
    });
    console.log("[BacktestChart] 예측 데이터 (첫 3개):", meanPredictionData.slice(0, 3));

    // 예측 데이터의 첫 번째 포인트 확인
    const firstPredictionPoint = meanPredictionData[0];
    const firstPredictionDate = firstPredictionPoint?.date;
    const firstPredictionValue = selectedPortfolioName ? firstPredictionPoint[selectedPortfolioName] : null;

    console.log("[BacktestChart] 예측 첫 번째 포인트:", {
      date: firstPredictionDate,
      value: firstPredictionValue,
      matchesDate: firstPredictionDate === lastBacktestDate,
      matchesValue: firstPredictionValue === lastBacktestValue
    });

    // 예측 데이터를 백테스팅 마지막 값에 맞춰 스케일링
    // 백엔드는 100 기준으로 예측하지만, 프론트엔드는 실제 금액을 사용
    let adjustedPredictionData = meanPredictionData;
    if (firstPredictionDate === lastBacktestDate && selectedPortfolioName && lastBacktestValue !== null && firstPredictionValue !== null) {
      // 첫 번째 포인트가 백테스팅 마지막 날짜와 같으면 스케일링 적용
      const scaleFactor = lastBacktestValue / firstPredictionValue;
      console.log("[BacktestChart] 스케일링 팩터:", scaleFactor, "백테스팅 값:", lastBacktestValue, "예측 첫 값:", firstPredictionValue);
      
      adjustedPredictionData = meanPredictionData.map((pred: any, idx: number) => {
        if (idx === 0) {
          // 첫 번째 포인트는 백테스팅 마지막 값으로 정확히 설정
          return {
            ...pred,
            date: lastBacktestDate,
            [selectedPortfolioName]: lastBacktestValue,
            코스피200: null,
          };
        } else {
          // 나머지 포인트는 스케일링 적용
          const scaledValue = selectedPortfolioName && pred[selectedPortfolioName] 
            ? (pred[selectedPortfolioName] as number) * scaleFactor 
            : pred[selectedPortfolioName];
          return {
            ...pred,
            [selectedPortfolioName]: scaledValue,
            코스피200: null,
          };
        }
      });
    }

    // 예측 데이터의 첫 번째 포인트가 백테스팅 마지막 포인트와 같은 날짜인지 확인
    // 백엔드에서 이미 첫 번째 날짜를 백테스팅 마지막 날짜로 설정했으므로 확인만
    const predictionToAdd = firstPredictionDate === lastBacktestDate
      ? adjustedPredictionData.slice(1) // 첫 번째 포인트 제거 (중복)
      : adjustedPredictionData; // 날짜가 다르면 모두 추가

    console.log("[BacktestChart] 추가할 예측 데이터 개수:", predictionToAdd.length);
    console.log("[BacktestChart] 추가할 예측 데이터 (첫 3개):", predictionToAdd.slice(0, 3));

    // 단순히 뒤에 추가
    const combined = [...safeCompareData, ...predictionToAdd];

    // 날짜 순으로 정렬 (안전장치)
    combined.sort((a: any, b: any) => {
      const dateA = new Date(a.date).getTime();
      const dateB = new Date(b.date).getTime();
      return dateA - dateB;
    });

    console.log("[BacktestChart] 결합된 데이터 (마지막 백테스팅 + 첫 예측):", {
      lastBacktest: combined[combined.length - predictionToAdd.length - 1],
      firstPrediction: combined[combined.length - predictionToAdd.length]
    });

    return combined;
  }, [safeCompareData, meanPredictionData, showPrediction, selectedPortfolioName]);

  // 시나리오 데이터도 백테스팅과 결합
  const combinedScenarioData = useMemo(() => {
    if (!showPrediction || scenarioData.length === 0 || safeCompareData.length === 0) {
      return [];
    }

    const lastBacktestPoint = safeCompareData[safeCompareData.length - 1];
    const lastBacktestDate = lastBacktestPoint?.date;
    const lastBacktestValue = selectedPortfolioName ? lastBacktestPoint[selectedPortfolioName] : null;

    return scenarioData.map((scenario: any[]) => {
      // 첫 번째 시나리오 포인트 확인
      const firstScenarioPoint = scenario[0];
      const firstScenarioDate = firstScenarioPoint?.date;
      const firstScenarioValue = selectedPortfolioName ? firstScenarioPoint[selectedPortfolioName] : null;

      // 스케일링 팩터 계산
      let scaleFactor = 1;
      if (firstScenarioDate === lastBacktestDate && selectedPortfolioName && lastBacktestValue !== null && firstScenarioValue !== null) {
        scaleFactor = lastBacktestValue / firstScenarioValue;
      }

      const adjustedScenario = scenario.map((item: any, idx: number) => {
        if (idx === 0 && selectedPortfolioName && lastBacktestValue !== null) {
          // 첫 번째 시나리오 포인트를 백테스팅 마지막 값과 동일하게 설정
          return {
            ...item,
            date: lastBacktestDate, // 날짜도 백테스팅 마지막 날짜로 설정
            [selectedPortfolioName]: lastBacktestValue,
            코스피200: null,
          };
        } else {
          // 나머지 포인트는 스케일링 적용
          const scaledValue = selectedPortfolioName && item[selectedPortfolioName] 
            ? (item[selectedPortfolioName] as number) * scaleFactor 
            : item[selectedPortfolioName];
          return {
            ...item,
            [selectedPortfolioName]: scaledValue,
            코스피200: null,
          };
        }
      });

      // 첫 번째 포인트는 중복이므로 제거
      const scenarioToAdd = adjustedScenario.slice(1);

      // 백테스팅 데이터와 결합 후 날짜 순으로 정렬
      const combined = [...safeCompareData, ...scenarioToAdd];
      combined.sort((a: any, b: any) => {
        const dateA = new Date(a.date).getTime();
        const dateB = new Date(b.date).getTime();
        return dateA - dateB;
      });

      return combined;
    });
  }, [safeCompareData, scenarioData, showPrediction, selectedPortfolioName]);


  // 그래프의 초기값 계산 (첫 번째 데이터 포인트의 포트폴리오 값)
  const graphInitialValue = useMemo(() => {
    if (!combinedChartData || combinedChartData.length === 0) return initialBudget;
    
    const firstData = combinedChartData[0];
    if (selectedPortfolioName && firstData[selectedPortfolioName]) {
      return firstData[selectedPortfolioName] as number;
    }
    // 포트폴리오 값이 없으면 코스피200 초기값 사용
    if (firstData.코스피200) {
      return firstData.코스피200 as number;
    }
    return initialBudget;
  }, [combinedChartData, selectedPortfolioName, initialBudget]);

  const compareColors = useMemo(() => [
    "var(--wj-pastel-red)",
    "var(--wj-pastel-blue)",
    "var(--wj-pastel-green)",
    "var(--wj-pastel-purple)",
  ], []);

  // X축 틱 필터링 함수 메모이제이션 (3월, 6월, 9월, 12월만 표시)
  const xAxisTicks = useMemo(() => {
    if (!combinedChartData || combinedChartData.length === 0) return [];

    const targetMonths = ['03', '06', '09', '12'];
    const monthMap = new Map<string, string>();

    combinedChartData.forEach((item: any) => {
      const month = item.date.substring(5, 7);
      const yearMonth = item.date.substring(0, 7);
      if (targetMonths.includes(month) && !monthMap.has(yearMonth)) {
        monthMap.set(yearMonth, item.date);
      }
    });

    return Array.from(monthMap.values());
  }, [combinedChartData]);

  // X축 틱 포맷 함수 (년.월 형식)
  const formatXAxisTick = (value: string) => {
    if (!value) return '';

    const year = value.substring(0, 4);
    const month = value.substring(5, 7);
    return `${year}.${month}`;
  };

  // 날짜 포맷 함수 (YYYY-MM-DD → YYYY년 M월 D일) - useCallback으로 메모이제이션
  const formatDate = useCallback((dateStr: string) => {
    if (!dateStr) return '';
    const [year, month, day] = dateStr.split('-');
    return `${year}년 ${parseInt(month)}월 ${parseInt(day)}일`;
  }, []);

  // 금액 포맷 함수 (소수점 제거) - useCallback으로 메모이제이션
  const formatAmount = useCallback((value: number) => {
    return Math.round(value).toLocaleString('ko-KR');
  }, []);

  return (
    <div className="p-4 overflow-hidden">
      {excludedAssetsMessage && (
        <Alert className="mb-4" type="info" showIcon>
          <div>
            <p className="font-medium mb-1">다음 항목은 백테스팅에서 제외되었습니다:</p>
            <p>{excludedAssetsMessage}</p>
          </div>
        </Alert>
      )}

      {combinedChartData.length === 0 ? (
        <div className="flex items-center justify-center" style={{ height: 400 }}>
          <Empty
            description="백테스팅을 실행하면 결과가 표시됩니다"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={400}>
        <LineChart
          data={combinedChartData}
          margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
          onMouseLeave={() => {
            hoveredDataRef.current = null;
          }}
        >
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
          <XAxis
            dataKey="date"
            ticks={xAxisTicks}
            tickFormatter={formatXAxisTick}
            tick={{ fontSize: 11 }}
            angle={-45}
            textAnchor="end"
            height={60}
          />
          <YAxis
            tick={{ fontSize: 11 }}
            tickFormatter={(value) => `₩${(value / 10000).toFixed(0)}만`}
            label={{ value: '포트폴리오 가치 (원)', angle: -90, position: 'insideLeft' }}
          />
          <Tooltip
            content={useCallback((props: any) => {
              // active가 false이거나 payload가 없으면 툴팁 표시 안 함
              if (!props.active || !props.payload || props.payload.length === 0) {
                return null;
              }

              // coordinate를 확인하여 그래프 영역 내부인지 체크
              // coordinate가 없거나 유효하지 않으면 툴팁 표시 안 함
              if (!props.coordinate || (props.coordinate.x === undefined && props.coordinate.y === undefined)) {
                return null;
              }

              const date = props.label;
              
              // date가 없거나 유효하지 않으면 툴팁 표시 안 함
              if (!date) {
                return null;
              }

              // 시나리오 라인은 툴팁에서 제외 (메인 라인만 표시)
              const filteredPayload = props.payload.filter((p: any) => {
                // 시나리오 라인 제외 (isScenario가 true인 경우)
                if (p.payload?.isScenario) {
                  return false;
                }
                return true;
              });

              // 필터링 후 payload가 없으면 툴팁 표시 안 함
              if (filteredPayload.length === 0) {
                return null;
              }

              const portfolioData = filteredPayload.find((p: any) => p.dataKey === selectedPortfolioName && !p.payload?.isScenario);
              const kospiData = filteredPayload.find((p: any) => p.dataKey === '코스피200');

              const portfolioValue = portfolioData?.value || 0;
              const kospiValue = kospiData?.value || 0;

              // ref만 사용하여 리렌더링 방지 (상태 업데이트 제거)
              const newData = {
                date,
                portfolio: portfolioValue,
                kospi: kospiValue,
              };
              
              const current = hoveredDataRef.current;
              if (
                !current ||
                current.date !== date ||
                current.portfolio !== portfolioValue ||
                current.kospi !== kospiValue
              ) {
                hoveredDataRef.current = newData;
              }

              // 시장 최대 낙폭 구간 내에 있는지 확인 (백테스팅 데이터만 확인, 예측 데이터 제외)
              const isInMaxDrawdownPeriod = kospiMaxDrawdownPeriod && 
                date >= kospiMaxDrawdownPeriod.startDate && 
                date <= kospiMaxDrawdownPeriod.endDate &&
                !props.payload.some((p: any) => p.payload?.isPrediction); // 예측 데이터가 아닐 때만

              // 최대 낙폭 구간 정보 계산 (백테스팅 데이터만)
              let maxDrawdownInfo = null;
              if (isInMaxDrawdownPeriod && kospiMaxDrawdownPeriod) {
                // 해당 구간의 최대 낙폭 계산 (백테스팅 데이터만)
                const periodData = safeCompareData.filter((d: any) => 
                  d.date >= kospiMaxDrawdownPeriod.startDate && 
                  d.date <= kospiMaxDrawdownPeriod.endDate &&
                  !d.isPrediction // 예측 데이터 제외
                );
                
                if (periodData.length > 0) {
                  const kospiValues = periodData.map((d: any) => d.코스피200).filter((v: any) => v != null);
                  if (kospiValues.length > 0) {
                    const peak = Math.max(...kospiValues);
                    const trough = Math.min(...kospiValues);
                    const maxDrawdownPercent = ((peak - trough) / peak * 100).toFixed(2);
                    maxDrawdownInfo = {
                      startDate: kospiMaxDrawdownPeriod.startDate,
                      endDate: kospiMaxDrawdownPeriod.endDate,
                      maxDrawdownPercent,
                    };
                  }
                }
              }

              // 구글 증권 그래프 스타일의 툴팁 (그래프 안에 표시)
              // 금액은 무조건 양수로 표시 (Math.max로 음수 방지)
              const safePortfolioValue = Math.max(0, portfolioValue);
              const safeKospiValue = Math.max(0, kospiValue);

              return (
                <div className="bg-[var(--surface)]/95 text-foreground rounded-lg p-3 shadow-lg border border-[var(--border)]">
                  <div className="text-sm font-semibold mb-2">
                    {formatDate(date)}
                  </div>
                  <div className="space-y-1 text-xs">
                    {portfolioData && (
                      <div className="flex items-center gap-2">
                        <div 
                          className="w-3 h-3 rounded-full" 
                          style={{ backgroundColor: portfolioData.color || 'var(--brand-main)' }}
                        />
                        <span className="text-muted-foreground">포트폴리오:</span>
                        <span className="font-semibold">₩{formatAmount(safePortfolioValue)}</span>
                      </div>
                    )}
                    {kospiData && (
                      <div className="flex items-center gap-2">
                        <div 
                          className="w-3 h-3 rounded-full" 
                          style={{ backgroundColor: kospiData.color || 'var(--wj-gray-500)' }}
                        />
                        <span className="text-muted-foreground">KOSPI200:</span>
                        <span className="font-semibold">₩{formatAmount(safeKospiValue)}</span>
                      </div>
                    )}
                    {maxDrawdownInfo && (
                      <>
                        <div className="border-t border-[var(--border)] my-2"></div>
                        <div className="bg-[var(--status-danger-bg)] rounded p-2 space-y-1">
                          <div className="text-[var(--status-danger)]/90 font-semibold text-xs">시장 최대 낙폭 구간</div>
                          <div className="text-[var(--status-danger)]/80 text-xs">
                            <div>기간: {formatDate(maxDrawdownInfo.startDate)} ~ {formatDate(maxDrawdownInfo.endDate)}</div>
                            <div>최대 낙폭: {maxDrawdownInfo.maxDrawdownPercent}%</div>
                          </div>
                        </div>
                      </>
                    )}
                  </div>
                </div>
              );
            }, [selectedPortfolioName, formatDate, formatAmount, kospiMaxDrawdownPeriod, safeCompareData])}
            cursor={{ stroke: 'var(--wj-gray-400)', strokeWidth: 1, strokeDasharray: '3 3' }}
            isAnimationActive={false}
          />
          <Legend 
            wrapperStyle={{ paddingTop: '20px' }}
            formatter={(value: string) => {
              // 시나리오 라인은 범례에서 제외 (이미 legendType="none"으로 설정되어 있지만 안전장치)
              if (value.includes('scenario') || value.includes('시나리오')) {
                return '';
              }
              return value;
            }}
            iconType="line"
          />

          {/* 기준선 (그래프의 초기값) */}
          {graphInitialValue > 0 && (
            <ReferenceLine
              y={graphInitialValue}
              stroke="var(--wj-gray-400)"
              strokeDasharray="3 3"
              strokeWidth={1}
              label={{ 
                value: '초기 투자금', 
                position: 'insideTopRight', 
                fontSize: 10, 
                fill: 'var(--wj-gray-500)',
                offset: 5
              }}
            />
          )}

          {/* 백테스팅과 예측 구간 구분선 */}
          {showPrediction && safeCompareData.length > 0 && (
            <ReferenceLine
              x={safeCompareData[safeCompareData.length - 1]?.date}
              stroke="var(--wj-gray-400)"
              strokeWidth={2}
              strokeDasharray="3 3"
              label={{ 
                value: '예측 시작', 
                position: 'insideTopLeft', 
                fontSize: 10, 
                fill: 'var(--wj-gray-500)',
                fontWeight: 'bold',
                offset: 10
              }}
            />
          )}

          {/* 코스피 최대 낙폭 구간 세로선 */}
          {kospiMaxDrawdownPeriod && (
            <>
              {/* 최대 낙폭 구간 배경 (투명한 빨간색) */}
              <ReferenceArea
                x1={kospiMaxDrawdownPeriod.startDate}
                x2={kospiMaxDrawdownPeriod.endDate}
                fill="var(--status-danger)"
                fillOpacity={0.1}
              />
              <ReferenceLine
                x={kospiMaxDrawdownPeriod.startDate}
                stroke="var(--status-danger)"
                strokeWidth={2}
                strokeDasharray="5 5"
              />
              <ReferenceLine
                x={kospiMaxDrawdownPeriod.endDate}
                stroke="var(--status-danger)"
                strokeWidth={2}
                strokeDasharray="5 5"
                label={{ 
                  value: '시장 최대 낙폭', 
                  position: 'insideTopLeft', 
                  fontSize: 10, 
                  fill: '#ef4444',
                  fontWeight: 'bold',
                  offset: 10
                }}
              />
            </>
          )}

          {/* KOSPI 벤치마크 라인 (예측 데이터 제외) */}
          <Line
            type="monotone"
            dataKey="코스피200"
            stroke="var(--wj-gray-500)"
            strokeWidth={2}
            dot={false}
            activeDot={false}
            name="KOSPI200"
            connectNulls={false}
          />

          {/* 몬테카를로 시나리오 라인들 (점선으로 표시) */}
          {showPrediction && selectedPortfolioName && combinedScenarioData.length > 0 && 
            combinedScenarioData.map((scenarioData: any[], idx: number) => (
              <Line
                key={`scenario-${idx}`}
                type="monotone"
                data={scenarioData}
                dataKey={selectedPortfolioName}
                stroke="var(--brand-main)"
                strokeWidth={1}
                strokeOpacity={0.2}
                strokeDasharray="2 2"
                dot={false}
                activeDot={false}
                isAnimationActive={false}
                connectNulls={true}
                legendType="none"
                hide={true}
              />
            ))
          }

          {/* 메인 포트폴리오 라인 (백테스팅 + 예측 구간 전체를 하나의 연속된 라인으로, 평균값) */}
          {selectedPortfolioName && (
            <Line
              type="monotone"
              dataKey={selectedPortfolioName}
              stroke="var(--brand-main)"
              strokeWidth={2}
              dot={(props: any) => {
                // 리밸런싱 날짜인 경우에만 초록색 점 표시 (예측 구간 제외)
                const dataPoint = props.payload;
                if (dataPoint?.isRebalance && !dataPoint?.isPrediction) {
                  return (
                    <circle
                      cx={props.cx}
                      cy={props.cy}
                      r={4}
                      fill="var(--status-success)"
                      stroke="var(--brand-main-foreground)"
                      strokeWidth={2}
                    />
                  );
                }
                return null;
              }}
              activeDot={false}
              name={showPrediction ? "나의 포트폴리오 (예측 포함)" : "나의 포트폴리오"}
              connectNulls={true}
            />
          )}

          {/* 비교 포트폴리오 */}
          {comparePortfolioIds?.map((pid, idx) => {
            const p = Array.isArray(portfolios) ? portfolios.find((item) => item.id === pid) : null;
            if (!p) return null;

            return (
              <Line
                key={pid}
                type="monotone"
                dataKey={p.name}
                stroke={compareColors[idx % compareColors.length]}
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 5 }}
              />
            );
          })}

        </LineChart>
      </ResponsiveContainer>
      )}

      {/* 분석 결과 (차트 아래) */}
      {backtestMetrics && selectedPortfolio && calculateYearlyReturns && combinedChartData.length > 0 && (
        <div className="mt-8 space-y-4">
          
          {/* 수익률 분석 */}
          <div className="p-4 bg-[var(--wj-pastel-blue)] rounded-lg">
            <h4 className="font-medium mb-4">수익률 분석</h4>
            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr className="border-b border-blue-200">
                    <th className="text-left p-2 font-semibold text-foreground">자산</th>
                    <th className="text-right p-2 font-semibold text-foreground">투자금액</th>
                    <th className="text-right p-2 font-semibold text-foreground">최종 금액</th>
                    <th className="text-right p-2 font-semibold text-foreground">연평균 수익률</th>
                    <th className="text-right p-2 font-semibold text-foreground">최고 연 수익률</th>
                    <th className="text-right p-2 font-semibold text-foreground">최저 연 수익률</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="border-b border-blue-100">
                    <td className="p-2 font-medium text-foreground">{selectedPortfolio.name}</td>
                    <td className="p-2 text-right">₩{Math.round(actualBudget || selectedPortfolio.budget).toLocaleString("ko-KR")}</td>
                    <td className={`p-2 text-right font-semibold ${parseFloat(backtestMetrics.portfolioReturn) >= 0 ? "text-market-positive" : "text-market-negative"}`}>
                      ₩{Math.round(backtestMetrics.finalPortfolio).toLocaleString("ko-KR")} ({parseFloat(backtestMetrics.portfolioReturn) >= 0 ? "+" : ""}{backtestMetrics.portfolioReturn}%)
                    </td>
                    <td className={`p-2 text-right ${calculateYearlyReturns.portfolio.annualized >= 0 ? "text-market-positive" : "text-market-negative"}`}>
                      {calculateYearlyReturns.portfolio.annualized >= 0 ? "+" : ""}{calculateYearlyReturns.portfolio.annualized.toFixed(2)}%
                    </td>
                    <td className="p-2 text-right text-market-positive">
                      +{calculateYearlyReturns.portfolio.best.toFixed(2)}%
                    </td>
                    <td className="p-2 text-right text-market-negative">
                      {calculateYearlyReturns.portfolio.worst.toFixed(2)}%
                    </td>
                  </tr>
                  <tr>
                    <td className="p-2 font-medium text-foreground">코스피200</td>
                    <td className="p-2 text-right">₩{Math.round(actualBudget || selectedPortfolio.budget).toLocaleString("ko-KR")}</td>
                    <td className={`p-2 text-right font-semibold ${parseFloat(backtestMetrics.kospiReturn) >= 0 ? "text-market-positive" : "text-market-negative"}`}>
                      ₩{Math.round(backtestMetrics.finalKospi).toLocaleString("ko-KR")} ({parseFloat(backtestMetrics.kospiReturn) >= 0 ? "+" : ""}{backtestMetrics.kospiReturn}%)
                    </td>
                    <td className={`p-2 text-right ${calculateYearlyReturns.kospi.annualized >= 0 ? "text-market-positive" : "text-market-negative"}`}>
                      {calculateYearlyReturns.kospi.annualized >= 0 ? "+" : ""}{calculateYearlyReturns.kospi.annualized.toFixed(2)}%
                    </td>
                    <td className="p-2 text-right text-market-positive">
                      +{calculateYearlyReturns.kospi.best.toFixed(2)}%
                    </td>
                    <td className="p-2 text-right text-market-negative">
                      {calculateYearlyReturns.kospi.worst.toFixed(2)}%
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* 리스크 분석 */}
          <div className={`p-4 rounded-lg ${parseFloat(backtestMetrics.portfolioMaxDrawdown) > parseFloat(backtestMetrics.kospiMaxDrawdown) ? "bg-status-danger" : "bg-status-success"}`}>
            <h4 className="font-medium mb-2">리스크 분석</h4>
            <p className="text-sm text-foreground">
              최대 낙폭은 <span className="font-bold text-market-negative">{backtestMetrics.portfolioMaxDrawdown}%</span>로 같은 기간 시장 최대 낙폭{" "}
              <span className="font-bold">{backtestMetrics.kospiMaxDrawdown}%</span>
              {parseFloat(backtestMetrics.portfolioMaxDrawdown) > parseFloat(backtestMetrics.kospiMaxDrawdown) ? (
                <span className="text-market-negative font-medium">보다 높아 위험도가 높습니다.</span>
              ) : (
                <span className="text-market-positive font-medium">보다 낮아 안정적입니다.</span>
              )}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
