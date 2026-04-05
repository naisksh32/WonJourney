import { useState, useEffect, useRef } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Card, Button, Alert, Tabs } from "antd";
import { ArrowLeft, Share2, FileText, LayoutDashboard, Loader2 } from "lucide-react";
import { jsPDF } from "jspdf";
import html2canvas from "html2canvas";

import { 
  getPortfolioValue, 
  getPortfolioAssets, 
  AssetValue, 
  getPortfolioById,
  getAIPortfolioAnalysis,
  getAvailableAssets,
  PortfolioAnalysisResponse,
  AvailableAsset,
  getDefaultPortfolio,
  setDefaultPortfolio,
} from "@/features/portfolio/api/portfolioApi";
import type { Portfolio } from "@/types/portfolio";

import {
  BacktestSettings,
  BacktestResults,
  PredictionSettings,
  PortfolioInfoCard,
  AnalysisChart,
} from "@/features/portfolio/components/dashboard";

import {
  calculateMaxDrawdown,
} from "@/features/portfolio/utils/backtestUtils";
import { usePortfolioContext } from "@/features/portfolio/contexts/PortfolioContext";
import { useBacktest } from "@/features/portfolio/hooks/useBacktest";
import { usePortfolioData } from "@/features/portfolio/hooks/usePortfolioData";
import { useDefaultPortfolio } from "@/features/portfolio/hooks/useDefaultPortfolio";

function PortfolioAnalysisPage() {
  const navigate = useNavigate();
  const { portfolioId } = useParams();
  const [searchParams] = useSearchParams();
  const isShareMode = searchParams.get('share') === 'true'; // 공유 모드 감지
  const contentRef = useRef<HTMLDivElement>(null);

  const [loading, setLoading] = useState(true);

  // portfolioId가 없으면 에러 처리
  if (!portfolioId) {
    return (
      <div className="container mx-auto p-8">
        <Card className="p-8 text-center">
          <p>잘못된 접근입니다.</p>
          <Button onClick={() => navigate("/app/portfolio")} className="mt-4">
            돌아가기
          </Button>
        </Card>
      </div>
    );
  }
  const {
    selectedPortfolio: contextPortfolio,
    portfolioValue: contextPortfolioValue,
    setSelectedPortfolio: setContextPortfolio,
    setPortfolioValue: setContextPortfolioValue,
    hasPortfolioData,
  } = usePortfolioContext();

  const [selectedPortfolio, setSelectedPortfolio] = useState<Portfolio | null>(null);
  const [assetValues, setAssetValues] = useState<AssetValue[]>([]);
  
  // 예측 관련 상태
  const [predictionData, setPredictionData] = useState<any[]>([]);
  const [showPrediction, setShowPrediction] = useState(false);
  const [predictionDays, setPredictionDays] = useState<number>(0);
  const [isPredicting, setIsPredicting] = useState(false);
  const [handlePredict, setHandlePredict] = useState<(() => void) | null>(null);
  
  // Context에서 가져온 데이터를 로컬 상태로 사용 (우선순위: Context > 로컬)
  const portfolioValue = contextPortfolioValue;
  
  // 포트폴리오 목록 (useBacktest 훅을 위해 필요)
  const [portfolios, setPortfolios] = useState<Portfolio[]>([]);
  const selectedPortfolioId = selectedPortfolio?.id || "";
  
  // 커스텀 훅 사용
  const { defaultPortfolioId, handleSetDefault, initializeSelectedPortfolio } = useDefaultPortfolio();
  const { isLoading, isRefreshing, lastUpdated, handleRefresh } = usePortfolioData({ selectedPortfolio });
  const {
    backtestState,
    backtestMetrics,
    handleRunBacktest,
    setBacktestYears,
    setRebalancingPeriod,
    resetBacktest,
  } = useBacktest({
    portfolios,
    selectedPortfolioId,
    isAnalysisMode: true, // 분석 페이지이므로 항상 true
    selectedPortfolio: selectedPortfolio || undefined,
  });

  // 포트폴리오 목록 업데이트 (useBacktest 훅을 위해)
  useEffect(() => {
    if (selectedPortfolio) {
      setPortfolios([selectedPortfolio]);
    }
  }, [selectedPortfolio]);

  // AI 분석 상태
  const [aiAnalysis, setAiAnalysis] = useState<PortfolioAnalysisResponse | null>(null);
  const [aiAnalysisLoading, setAiAnalysisLoading] = useState(false);
  const aiAnalysisExecutedRef = useRef(false); // AI 분석 실행 여부 추적

  // 포트폴리오 데이터 로드
  useEffect(() => {
    const fetchPortfolio = async () => {
      if (!portfolioId) {
        setLoading(false);
        return;
      }

      const portfolioIdNum = parseInt(portfolioId);
      
      // Context에 이미 같은 포트폴리오가 있고 데이터도 있으면 즉시 사용
      if (contextPortfolio?.portfolio_id === portfolioIdNum && hasPortfolioData(portfolioIdNum)) {
        setSelectedPortfolio(contextPortfolio);
        setLoading(false);
        return;
      }

      try {
        const portfolio = await getPortfolioById(portfolioIdNum);
        setSelectedPortfolio(portfolio);
        setContextPortfolio(portfolio);
        
        // Context에 데이터가 없으면 로드
        if (!hasPortfolioData(portfolioIdNum)) {
          const valueResult = await getPortfolioValue(portfolioIdNum);
          setContextPortfolioValue({
            currentValue: valueResult.total_current,
            returnRate: valueResult.return_rate,
          });
        }

        // 자산별 현황 데이터 로드
        try {
          const assetsData = await getPortfolioAssets(portfolioIdNum);
          setAssetValues(assetsData);
        } catch (error) {
          console.error("자산 데이터 로드 실패:", error);
        }
      } catch (error) {
        console.error("포트폴리오 로드 실패:", error);
        setSelectedPortfolio(null);
      } finally {
        setLoading(false);
      }
    };

    fetchPortfolio();
  }, [portfolioId, contextPortfolio, hasPortfolioData, setContextPortfolio, setContextPortfolioValue]);

  // 포트폴리오 변경 시 백테스팅 초기화
  useEffect(() => {
    resetBacktest();
    setPredictionData([]);
    setShowPrediction(false);
    setPredictionDays(0);
  }, [selectedPortfolio?.id, resetBacktest]);
  
  // 분석 모드 진입 시 자동으로 4년 백테스팅 실행 (useBacktest 훅에서 처리)
  // 하지만 여기서는 수동 실행으로 변경

  // 포트폴리오 수정
  const handleEditPortfolio = (portfolio: Portfolio) => {
    if (portfolio.portfolio_id) {
      navigate(`/app/portfolio/edit/${portfolio.portfolio_id}`);
    }
  };

  // 백테스팅 완료 후 AI 분석 호출 (한 번만 실행)
  useEffect(() => {
    if (
      backtestState.hasRun && 
      backtestState.data.length > 0 && 
      portfolioValue && 
      backtestMetrics &&
      !aiAnalysisExecutedRef.current &&
      !aiAnalysisLoading
    ) {
      aiAnalysisExecutedRef.current = true; // 실행 플래그 설정
      runAIAnalysis(backtestState.data);
    }
  }, [backtestState.hasRun, backtestState.data.length, portfolioValue, backtestMetrics, aiAnalysisLoading]);
  
  // 백테스팅이 초기화되면 AI 분석 플래그도 리셋
  useEffect(() => {
    if (!backtestState.hasRun) {
      aiAnalysisExecutedRef.current = false;
      setAiAnalysis(null);
    }
  }, [backtestState.hasRun]);

  // AI 분석 실행
  const runAIAnalysis = async (chartData: any[]) => {
    if (!selectedPortfolio || !portfolioValue || !backtestMetrics) return;

    setAiAnalysisLoading(true);
    setAiAnalysis(null);
    
    try {
      // 백테스팅 결과 계산 (backtestMetrics 사용)
      const marketReturnCalc = parseFloat(backtestMetrics.kospiReturn);
      const portfolioReturnCalc = parseFloat(backtestMetrics.portfolioReturn);
      const kospiMDDCalc = parseFloat(backtestMetrics.kospiMaxDrawdown);
      const portfolioMDDCalc = parseFloat(backtestMetrics.portfolioMaxDrawdown);

      // 보유 종목 정보 구성
      const holdings = assetValues.map((asset) => ({
        name: asset.asset_name,
        weight: (asset.current_amount / portfolioValue.currentValue) * 100,
        return_rate: asset.return_rate,
        sector: asset.asset_type,
        current_amount: asset.current_amount,
      }));

      // 투자 가능 종목 목록 조회
      const availableAssets = await getAvailableAssets();
      console.log(`📋 투자 가능 종목 ${availableAssets.length}개 로드됨`);

      // AI 분석 API 호출
      const response = await getAIPortfolioAnalysis({
        total_value: portfolioValue.currentValue,
        initial_value: selectedPortfolio.budget,
        return_rate: portfolioValue.returnRate,
        portfolio_return: portfolioReturnCalc,
        market_return: marketReturnCalc,
        max_drawdown: portfolioMDDCalc,
        market_drawdown: kospiMDDCalc,
        period_years: backtestState.years,
        holdings,
        available_assets: availableAssets, // DB에 있는 종목만 추천하도록
      });

      setAiAnalysis(response);
      console.log("✅ AI 분석 완료:", response);
    } catch (error) {
      console.error("AI 분석 실패:", error);
      setAiAnalysis(null);
    } finally {
      setAiAnalysisLoading(false);
    }
  };

  // 로딩 중
  if (loading) {
    return (
      <div className="container mx-auto p-8">
        <Card className="p-8 text-center">
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-main)]" />
            <p className="text-muted-foreground">포트폴리오를 불러오는 중...</p>
          </div>
        </Card>
      </div>
    );
  }

  // 포트폴리오가 없거나 잘못된 ID
  if (!portfolioId || !selectedPortfolio) {
    return (
      <div className="container mx-auto p-8">
        <Card className="p-8 text-center">
          <p>포트폴리오를 찾을 수 없습니다.</p>
          <Button onClick={() => navigate("/app/portfolio")} className="mt-4">
            돌아가기
          </Button>
        </Card>
      </div>
    );
  }


  return (
    <div ref={contentRef} className="container mx-auto p-8">

      {/* 포트폴리오 정보 카드 및 자산 배분 */}
      {selectedPortfolio && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <div className="relative lg:col-span-1 space-y-6">
            <PortfolioInfoCard
              portfolio={selectedPortfolio}
              defaultPortfolioId={defaultPortfolioId}
              isLoading={isLoading}
              isRefreshing={isRefreshing}
              currentValue={portfolioValue?.currentValue}
              returnRate={portfolioValue?.returnRate}
              onSetDefault={handleSetDefault}
              onEdit={handleEditPortfolio}
              onDelete={undefined}
              onRefresh={handleRefresh}
              showDashboardButton={!isShareMode}
              onDashboardClick={() => navigate("/app/portfolio")}
            />
            
            {/* 백테스팅 설정 및 예측 설정 */}
            <div className="space-y-6">
              <BacktestSettings
                years={backtestState.years}
                rebalancingPeriod={backtestState.rebalancingPeriod}
                loading={backtestState.loading}
                onYearsChange={setBacktestYears}
                onRebalancingPeriodChange={setRebalancingPeriod}
                onRunBacktest={handleRunBacktest}
              />
              
              {/* 예측 설정 */}
              <PredictionSettings
                hasRun={backtestState.hasRun}
                predictionDays={predictionDays}
                onPredictionDaysChange={setPredictionDays}
                onPredict={handlePredict || (() => {})}
                isPredicting={isPredicting}
              />
            </div>
          </div>
          
          {/* 자산 분석 (Tabs) */}
          <div className="lg:col-span-2">
            <Card className="p-6">
              {!isShareMode && (
                <div className="flex justify-end mb-4">
                  <div className="flex items-center gap-2">
                    <Button
                      size="small"
                      onClick={() => {
                        // 공유링크 생성 로직 (share=true 파라미터 추가)
                        const shareUrl = `${window.location.origin}/app/portfolio/analysis/${portfolioId}?share=true`;
                        navigator.clipboard.writeText(shareUrl).then(() => {
                          alert("공유 링크가 클립보드에 복사되었습니다!");
                        }).catch(() => {
                          alert("공유 링크 복사에 실패했습니다.");
                        });
                      }}
                      icon={<Share2 className="h-4 w-4" />}
                    >
                      공유링크 생성
                    </Button>
                    <Button
                      size="small"
                      onClick={async () => {
                          try {
                            if (!contentRef.current) {
                              alert("컨텐츠를 찾을 수 없습니다.");
                              return;
                            }

                            const element = contentRef.current;
                            
                            // 스크롤 위치 저장
                            const scrollY = window.scrollY;
                            const scrollX = window.scrollX;
                            
                            // 스크롤을 맨 위로 이동
                            window.scrollTo(0, 0);
                            
                            // 잠시 대기 (스크롤 애니메이션 완료 대기)
                            await new Promise(resolve => setTimeout(resolve, 100));
                            
                            const canvas = await html2canvas(element, {
                              scale: 2,
                              useCORS: true,
                              logging: false,
                              scrollX: 0,
                              scrollY: 0,
                              windowWidth: element.scrollWidth,
                              windowHeight: element.scrollHeight,
                            });
                            
                            // 원래 스크롤 위치로 복원
                            window.scrollTo(scrollX, scrollY);
                            
                            const imgData = canvas.toDataURL("image/png");
                            const pdf = new jsPDF("p", "mm", "a4");
                            const imgWidth = 210; // A4 width in mm
                            const pageHeight = 297; // A4 height in mm
                            const imgHeight = (canvas.height * imgWidth) / canvas.width;
                            let heightLeft = imgHeight;
                            let position = 0;

                            pdf.addImage(imgData, "PNG", 0, position, imgWidth, imgHeight);
                            heightLeft -= pageHeight;

                            while (heightLeft >= 0) {
                              position = heightLeft - imgHeight;
                              pdf.addPage();
                              pdf.addImage(imgData, "PNG", 0, position, imgWidth, imgHeight);
                              heightLeft -= pageHeight;
                            }

                            const portfolioName = selectedPortfolio?.name || "포트폴리오_분석";
                            pdf.save(`${portfolioName}_${new Date().toISOString().split("T")[0]}.pdf`);
                          } catch (error) {
                            console.error("PDF 생성 실패:", error);
                            alert("PDF 생성에 실패했습니다.");
                          }
                        }}
                    >
                      <FileText className="h-4 w-4 mr-2" />
                      PDF 생성
                    </Button>
                  </div>
                </div>
              )}
              <Tabs
                defaultActiveKey="allocation"
                items={[
                  {
                    key: "allocation",
                    label: "자산 배분",
                    children: (
                      <AnalysisChart
                        assets={selectedPortfolio.assets}
                        totalValue={selectedPortfolio.budget}
                      />
                    ),
                  },
                  {
                    key: "backtest",
                    label: "백테스팅 결과",
                    children: (
                      <BacktestResults
                        backtestData={backtestState.data}
                        backtestMetrics={backtestMetrics}
                        excludedAssetsMessage={backtestState.excludedAssetsMessage}
                        selectedPortfolio={selectedPortfolio}
                        dateRange={backtestState.dateRange}
                        backtestYears={backtestState.years}
                        rebalancingPeriod={backtestState.rebalancingPeriod}
                        actualBudget={backtestState.actualBudget}
                        kospiMaxDrawdownPeriod={backtestState.kospiMaxDrawdownPeriod}
                        predictionData={predictionData}
                        showPrediction={showPrediction}
                        onSetPredictionData={setPredictionData}
                        onSetShowPrediction={setShowPrediction}
                        predictionDays={predictionDays}
                        onPredictReady={(handlePredictFn, isPredictingState) => {
                          setHandlePredict(() => handlePredictFn);
                          if (isPredictingState !== isPredicting) {
                            setIsPredicting(isPredictingState);
                          }
                        }}
                      />
                    ),
                  },
                  ...(backtestState.hasRun && backtestState.data.length > 0 && backtestMetrics
                    ? [
                        {
                          key: "ai",
                          label: "AI 분석",
                          children: (
                            <div className="p-4 bg-gradient-to-br from-[var(--wj-pastel-purple)] to-[var(--wj-pastel-blue)] rounded-lg">
                              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                                <span className="text-[var(--wj-purple)]">🤖</span> AI 추천
                              </h3>
                              
                              {aiAnalysisLoading ? (
                                <div className="p-8 text-center">
                                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600 mx-auto mb-4"></div>
                                  <p className="text-muted-foreground">AI가 포트폴리오를 분석하고 추천을 생성하고 있습니다...</p>
                                </div>
                              ) : aiAnalysis?.status === "success" ? (
                                <div className="space-y-4">
                                  {/* 포트폴리오 종합 평가 */}
                                  {aiAnalysis.portfolio_evaluation && (
                                    <div className="p-4 bg-surface rounded-lg shadow-sm overflow-hidden">
                                      <h4 className="font-medium mb-2 text-[var(--wj-purple)]">📊 포트폴리오 종합 평가</h4>
                                      <p className="text-sm text-foreground break-words" style={{ whiteSpace: "pre-wrap" }}>
                                        {aiAnalysis.portfolio_evaluation}
                                      </p>
                                    </div>
                                  )}
                                  
                                  {/* 자산 배분 추천 */}
                                  {aiAnalysis.allocation_recommendation && (
                                    <div className="p-4 bg-surface rounded-lg shadow-sm overflow-hidden">
                                      <h4 className="font-medium mb-2 text-[var(--wj-purple)]">🔄 자산 배분 추천</h4>
                                      <p className="text-sm text-foreground break-words" style={{ whiteSpace: "pre-wrap" }}>
                                        {aiAnalysis.allocation_recommendation}
                                      </p>
                                    </div>
                                  )}
                                </div>
                              ) : (
                                /* AI 분석 실패 또는 대기 중일 때 기본 표시 */
                                <div className="space-y-4">
                                  <div className="p-4 bg-surface rounded-lg shadow-sm overflow-hidden">
                                    <h4 className="font-medium mb-2 text-[var(--wj-purple)]">안정성 개선 제안</h4>
                                    <p className="text-sm text-foreground mb-3 break-words">
                                      {backtestMetrics && parseFloat(backtestMetrics.portfolioMaxDrawdown) > parseFloat(backtestMetrics.kospiMaxDrawdown) ? (
                                        <>
                                          현재 포트폴리오의 낙폭이 시장 대비 높습니다. 
                                          안정성이 높은 자산을 편입하여 리스크를 낮추는 것을 고려해보세요.
                                        </>
                                      ) : (
                                        <>
                                          현재 포트폴리오는 시장 대비 안정적입니다. 
                                          추가 수익을 위해 성장성 있는 자산을 일부 편입하는 것을 고려해보세요.
                                        </>
                                      )}
                                    </p>
                                    <ul className="text-sm text-foreground space-y-2">
                                      <li className="flex items-start gap-2">
                                        <span className="text-[var(--wj-blue)] mt-1">•</span>
                                        <span>채권 비중을 늘려 안정성을 확보하세요 (권장: 전체의 20-30%)</span>
                                      </li>
                                      <li className="flex items-start gap-2">
                                        <span className="text-[var(--wj-blue)] mt-1">•</span>
                                        <span>배당주를 추가하여 꾸준한 현금흐름을 만드세요</span>
                                      </li>
                                      <li className="flex items-start gap-2">
                                        <span className="text-[var(--wj-blue)] mt-1">•</span>
                                        <span>ETF를 활용하여 분산투자 효과를 높이세요</span>
                                      </li>
                                    </ul>
                                  </div>
                                </div>
                              )}
                            </div>
                          ),
                        },
                      ]
                    : []),
                ]}
              />
            </Card>
          </div>
        </div>
      )}

    </div>
  );
}

export default PortfolioAnalysisPage;