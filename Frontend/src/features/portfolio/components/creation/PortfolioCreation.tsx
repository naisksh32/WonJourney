import { useState, useRef, useEffect } from "react";

import { Card, Input, Button, Badge } from "antd";
const { Search: InputSearch } = Input;

import { Pencil, Trash2, Check } from "lucide-react";

import { Portfolio, PortfolioAsset, PortfolioRequest } from "@/types/portfolio";

import { EditAssetDialog } from "@/features/portfolio/components/dialogs/EditAssetDialog";
import { AssetAddForm } from "@/features/portfolio/components/creation/AssetAddForm";
import { AllocationChart } from "@/features/portfolio/components/dashboard/AllocationChart";
import { RiskCard } from "@/features/portfolio/components/dashboard/RiskCard";

// ===========================
// 타입, 상수
// ===========================
interface PortfolioCreationProps {
  onCreatePortfolio?: (portfolio: PortfolioRequest) => void;
  onUpdatePortfolio?: (portfolio: PortfolioRequest) => void;
  initialData?: {
    portfolioId?: number;
    portfolioName: string;
    budget: number;
    assets: PortfolioAsset[];
  };
  mode?: "create" | "edit";
}

const TYPE_LABELS = {
  ST: "주식",
  EF: "ETF",
  BD: "채권",
  CH: "현금",
} as const;

// ===========================
// 컴포넌트 시작
// ===========================
export function PortfolioCreation({ 
  onCreatePortfolio, 
  onUpdatePortfolio, 
  initialData, 
  mode = "create" 
}: PortfolioCreationProps) {
  const [portfolioName, setPortfolioName] = useState<string>(initialData?.portfolioName || "");
  const [budget, setBudget] = useState<string>(initialData?.budget ? String(initialData.budget) : "");
  const [confirmedBudget, setConfirmedBudget] = useState<string>(initialData?.budget ? String(initialData.budget) : "");
  const [assets, setAssets] = useState<PortfolioAsset[]>(initialData?.assets || []);
  const [showCards, setShowCards] = useState(false); // 카드 슬라이딩 제어

  // 🔥 추가된 에러 상태
  const [error, setError] = useState<string | null>(null);

  // 🔥 이전 유효한 예산 값 저장
  const previousValidBudget = useRef<string>(initialData?.budget ? String(initialData.budget) : "");
  
  // 🔥 에러 메시지 ref (각 위치별)
  const budgetErrorRef = useRef<HTMLSpanElement | null>(null);
  const assetListErrorRef = useRef<HTMLDivElement | null>(null);
  const nameErrorRef = useRef<HTMLSpanElement | null>(null);
  
  // 🔥 총 예산 입력 필드 ref
  const budgetInputRef = useRef<any>(null);

  const [selectedCategory, setSelectedCategory] =
    useState<"전체" | "주식" | "ETF" | "채권" | "현금">("전체");

  // 🔥 initialData 변경 시 상태 업데이트 (편집 모드)
  useEffect(() => {
    if (initialData) {
      setPortfolioName(initialData.portfolioName || "");
      const budgetStr = initialData.budget ? String(initialData.budget) : "";
      setBudget(budgetStr);
      setConfirmedBudget(budgetStr);
      previousValidBudget.current = budgetStr;
      setAssets(initialData.assets || []);
    }
  }, [initialData]);

  const [editingAsset, setEditingAsset] = useState<PortfolioAsset | null>(null);
  const [editDialogOpen, setEditDialogOpen] = useState(false);

  const totalBudget = parseFloat(confirmedBudget) || 0;
  const usedBudget = assets.reduce(
    (sum, asset) =>
      sum + (asset.amount || asset.quantity * asset.purchase_price || 0),
    0
  );

  const remainingBudget = totalBudget - usedBudget;
  const budgetProgress = totalBudget > 0 ? (usedBudget / totalBudget) * 100 : 0;

  // 🔥 예산 확인 함수 (엔터나 버튼 클릭 시에만 실행)
  const handleConfirmBudget = () => {
    const newBudgetValue = budget.replace(/[^0-9]/g, "");
    const newBudgetNum = parseFloat(newBudgetValue) || 0;
    
    // 🔥 JavaScript 안전 범위 초과 체크
    if (newBudgetNum > Number.MAX_SAFE_INTEGER) {
      setError("입력 가능한 최대 금액을 초과했습니다!");
      setBudget(previousValidBudget.current);
      return;
    }
    
    // 🔥 자산이 있는데 예산을 0이나 빈값으로 설정
    if (usedBudget > 0 && newBudgetNum === 0) {
      setError("담겨진 자산보다 예산이 작습니다! 자산을 먼저 수정하세요.");
      setBudget(previousValidBudget.current);
      return;
    }
    
    // 🔥 이미 담긴 자산보다 적은 예산으로 수정 불가
    if (usedBudget > 0 && newBudgetNum > 0 && newBudgetNum < usedBudget) {
      setError("담겨진 자산보다 예산이 작습니다! 자산을 먼저 수정하세요.");
      setBudget(previousValidBudget.current);
    } else if (newBudgetNum < 1 && newBudgetValue.length > 0) {
      setError("1 이상의 숫자를 입력하세요!");
      setBudget(previousValidBudget.current);
    } else {
      previousValidBudget.current = newBudgetValue;
      setConfirmedBudget(newBudgetValue);
      setError(null);
    }
  };

  // 🔥 에러 발생 시 자동 스크롤
  useEffect(() => {
    if (!error) return;
    
    let targetRef = null;
    if (error.includes("예산") || error.includes("담겨진") || error.includes("1 이상")) {
      targetRef = budgetErrorRef.current;
    } else if (error.includes("자산을 최소")) {
      targetRef = assetListErrorRef.current;
    } else if (error.includes("이름")) {
      targetRef = nameErrorRef.current;
    }
    
    if (targetRef) {
      targetRef.scrollIntoView({ 
        behavior: 'smooth', 
        block: 'center' 
      });
    }
  }, [error]);

  // ===========================
  // 배분 계산
  // ===========================
  const allocationData = assets.reduce((acc, asset) => {
    let label = "";

    if (asset.asset_type === "ST" || asset.asset_type === "EF") label = "주식";
    else if (asset.asset_type === "BD") label = "채권";
    else if (asset.asset_type === "CH") label = "현금";

    const existing = acc.find((item) => item.name === label);

    if (existing) existing.value += asset.amount;
    else acc.push({ name: label, value: asset.amount });

    return acc;
  }, []);

  // ===========================
  // 리스크 평가
  // ===========================
  const getRiskAssessment = () => {
    if (usedBudget === 0) return null;

    const getAmountByType = (code: "ST" | "EF" | "BD" | "CH") =>
      assets
        .filter((a) => a.asset_type === code)
        .reduce((sum, a) => sum + a.amount, 0);

    const stockAmount =
      getAmountByType("ST") + getAmountByType("EF");

    const bondAmount = getAmountByType("BD");
    const cashAmount = getAmountByType("CH");

    const stockRatio = (stockAmount / usedBudget) * 100;
    const bondRatio = (bondAmount / usedBudget) * 100;
    const cashRatio = (cashAmount / usedBudget) * 100;

    let level = "";
    let desc = "";

    if (stockRatio >= 70) {
      level = "높은 리스크";
      desc = "주식 비중이 매우 높습니다. 높은 수익 가능성이 있지만 변동성이 큽니다.";
    } else if (stockRatio >= 50) {
      level = "중상 리스크";
      desc = "공격적인 포트폴리오입니다.";
    } else if (cashRatio >= 50) {
      level = "낮은 리스크";
      desc = "현금 비중이 높아 안정적이지만 인플레이션 리스크가 있습니다.";
    } else if (bondRatio >= 40) {
      level = "중하 리스크";
      desc = "채권 중심의 안정적인 구성입니다.";
    } else {
      level = "중간 리스크";
      desc = "위험과 수익이 균형 잡혀 있습니다.";
    }

    return {
      level,
      description: desc,
      breakdown: {
        주식: stockRatio.toFixed(1),
        채권: bondRatio.toFixed(1),
        현금: cashRatio.toFixed(1),
      },
    };
  };

  const riskAssessment = getRiskAssessment();

  // ===========================
  // 자산 추가
  // ===========================
  const handleAddAsset = (asset: Omit<PortfolioAsset, "id">, shouldMerge?: boolean) => {
    // 첫 번째 자산 추가 시 카드들 표시
    if (assets.length === 0) {
      setShowCards(true);
    }
    
    if (shouldMerge) {
      // 🔥 기존 자산과 합산
      setAssets((prev) => {
        const existingIndex = prev.findIndex(a => a.asset_name === asset.asset_name);
        
        if (existingIndex === -1) {
          // 기존 자산이 없으면 그냥 추가 (이 경우는 발생하지 않아야 함)
          const amount = asset.quantity * asset.purchase_price;
          return [...prev, {
            id: Date.now().toString(),
            ...asset,
            amount,
          }];
        }
        
        const existing = prev[existingIndex];
        
        // 평균 매입가 계산: (기존금액 + 추가금액) / (기존수량 + 추가수량)
        const totalAmount = existing.amount + (asset.quantity * asset.purchase_price);
        const totalQuantity = existing.quantity + asset.quantity;
        const avgPrice = Math.round(totalAmount / totalQuantity);
        
        // 기존 자산 업데이트
        const updated = [...prev];
        updated[existingIndex] = {
          ...existing,
          purchase_price: avgPrice,
          quantity: totalQuantity,
          amount: totalAmount,
        };
        
        return updated;
      });
    } else {
      // 🔥 일반 추가
    const amount = asset.quantity * asset.purchase_price;

    const newAsset: PortfolioAsset = {
      id: Date.now().toString(),
      ...asset,
      amount,
    };

    setAssets((prev) => [...prev, newAsset]);
    }
    
    setError(null);
  };

    // ===========================
  // 자산 삭제 & 수정
  // ===========================
  const handleDelete = (id: string) => {
    setAssets(assets.filter((asset) => asset.id !== id));
    setError(null);
  };

  const handleEdit = (asset: PortfolioAsset) => {
    setEditingAsset(asset);
    setEditDialogOpen(true);
  };

  const handleSaveEdit = (updated: PortfolioAsset) => {
    setAssets((prev) => {
      // 🔥 현금 합산 처리: 원래 편집하던 항목 삭제
      if (editingAsset && editingAsset.id !== updated.id) {
        // 다른 항목과 합산된 경우 (id가 변경됨)
        return prev
          .filter(a => a.id !== editingAsset.id) // 원래 항목 삭제
          .map(a => a.id === updated.id ? updated : a); // 합산된 항목 업데이트
      }
      
      // 일반 수정
      return prev.map((a) => (a.id === updated.id ? updated : a));
    });

    setEditDialogOpen(false);
    setEditingAsset(null);
    setError(null);
  };

  // ===========================
  // 저장 처리
  // ===========================
  const handleSave = () => {
    // ⚠ 예산 없음
    if (totalBudget <= 0) {
      setError("총 예산을 입력해주세요!");
      return;
    }

    // ⚠ 자산 없음
    if (assets.length === 0) {
      setError("자산을 최소 1개 이상 추가해주세요!");
      return;
    }

    // ⚠ 이름 없음
    if (!portfolioName.trim()) {
      setError("포트폴리오 이름을 입력해주세요!");
      return;
    }

    // 🔥 기존 잉여금 제거 (중복 방지)
    let finalAssets = assets.filter(a => a.asset_name !== "잉여금");

    // 🔥 잉여금 confirm → alert 유지
    if (remainingBudget > 0) {
      const confirmed = window.confirm(
        "금액이 남았습니다. 저장하시겠습니까?\n(남은 금액은 잉여금으로 저장됩니다.)"
      );

      if (!confirmed) return;

      // 새 잉여금 추가 (백엔드에서 기존 잉여금과 합산 처리됨)
      finalAssets.push({
        id: Date.now().toString(),
        asset_code: null,
        asset_name: "잉여금",
        asset_type: "CH",
        sector: null,
        purchase_price: remainingBudget,
        quantity: 1,
        purchased_at: null,
        amount: remainingBudget,
      });
    }

    // 🔥 저장 요청 (create or update)
    const portfolioData = {
      portfolio_name: portfolioName,
      assets: finalAssets.map((a) => ({
        asset_code: a.asset_code,
        asset_name: a.asset_name,
        asset_type: a.asset_type,
        sector: a.sector,
        purchase_price: a.purchase_price,
        quantity: a.quantity,
        purchased_at: a.purchased_at ?? null,
      })),
    };

    if (mode === "edit" && onUpdatePortfolio) {
      onUpdatePortfolio(portfolioData);
    } else if (mode === "create" && onCreatePortfolio) {
      onCreatePortfolio(portfolioData);
    }
  };

  // ===========================
  // JSX
  // ===========================
  return (
    <div className="container mx-auto p-8 space-y-6">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-wj-blue mb-2">
          {mode === "edit" ? "포트폴리오 수정" : "새 포트폴리오 만들기"}
        </h1>
        <p className="text-muted-foreground">
          {mode === "edit" 
            ? "포트폴리오 정보를 수정하고 자산을 관리하세요" 
            : "예산을 설정하고 자산을 추가하여 나만의 포트폴리오를 구성하세요"}
        </p>
      </div>

      {/* 예산 입력 */}
      <Card className="p-8 wj-card">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
          <label htmlFor="budget" className="text-foreground">
            총 예산 (₩)
          </label>
            {/* 🔥 예산 관련 에러만 표시 */}
            {error && (error.includes("예산") || error.includes("담겨진") || error.includes("1 이상")) && (
              <span 
                ref={budgetErrorRef}
                className="text-sm text-status-danger ml-2"
              >
                {error}
              </span>
            )}
          </div>

          <InputSearch
            ref={budgetInputRef}
            id="budget"
            value={budget ? parseFloat(budget).toLocaleString() : ""}
            onChange={(e) => {
              const filtered = e.target.value.replace(/[^0-9]/g, "");
              // 🔥 최대 15자리로 제한 (100조원까지)
              if (filtered.length <= 15) {
                setBudget(filtered);
              }
            }}
            onSearch={(value) => {
              // value는 포맷팅된 값이므로 숫자만 추출
              const numericValue = value.replace(/[^0-9]/g, "");
              if (numericValue) {
                setBudget(numericValue);
              }
              handleConfirmBudget();
              // 포커스 해제 - ref를 통해 input 요소에 직접 접근
              if (budgetInputRef.current?.input) {
                budgetInputRef.current.input.blur();
              }
            }}
            onKeyDown={(e) => {
              // Enter 키를 눌렀을 때도 blur 처리
              if (e.key === 'Enter') {
                e.preventDefault();
                setTimeout(() => {
                  if (budgetInputRef.current?.input) {
                    budgetInputRef.current.input.blur();
                  }
                }, 0);
              }
            }}
            placeholder="금액을 입력하세요."
            enterButton={<Check className="h-4 w-4" />}
            className="mt-2 rounded-2xl"
            style={{ height: '48px' }}
          />
          <p className="text-xs text-muted-foreground mt-1">
            * 최대 15자리까지 입력 가능합니다
          </p>

          {totalBudget > 0 && (
            <>
              <div className="space-y-3 pt-4">
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">
                    사용 금액: <span className="text-wj-blue">
                      ₩{usedBudget.toLocaleString("ko-KR")}
                    </span>
                  </span>

                  <span className="text-muted-foreground">
                    남은 금액:{" "}
                    <span
                      className={
                        remainingBudget >= 0
                          ? "text-wj-green"
                          : "text-status-danger"
                      }
                    >
                      ₩{remainingBudget.toLocaleString("ko-KR")}
                    </span>
                  </span>
                </div>

                <div className="w-full h-3 bg-wj-green rounded-full overflow-hidden mt-2">
                  <div
                    className="h-full bg-wj-blue transition-all duration-300"
                    style={{
                      width: `${budgetProgress}%`,
                      minWidth:
                        budgetProgress > 0 && budgetProgress < 1
                          ? "4px"
                          : "0",
                    }}
                  />
                </div>

                <p className="text-xs text-muted-foreground text-right mt-1">
                  {budgetProgress.toFixed(1)}% 사용됨
                </p>
              </div>
            </>
          )}
        </div>
      </Card>

      {/* =========================== */}
      {/* Main Section */}
      {/* =========================== */}
      <div
        className={`mt-6 transition-all duration-700 ease-in-out ${
          assets.length === 0
            ? ""
            : totalBudget > 0
            ? "grid grid-cols-1 lg:grid-cols-2 gap-6"
            : ""
        }`}
      >
        {/* 자산이 없을 때: 전체 너비로 자산 추가 폼만 표시 */}
        {assets.length === 0 ? (
          totalBudget > 0 && (
            <div 
              className={`w-full slide-transition ${
                totalBudget > 0
                  ? "slide-visible max-h-[2000px]"
                  : "slide-hidden-up max-h-0"
              }`}
            >
              <AssetAddForm
                remainingBudget={remainingBudget}
                onAddAsset={handleAddAsset}
                existingAssets={assets}
                totalBudget={totalBudget}
              />
            </div>
          )
        ) : (
            <>
              {/* LEFT — Charts */}
              <div className="space-y-6">
                <div
                  className={`slide-transition ${
                    assets.length > 0
                      ? "slide-visible max-h-[1000px] mt-0"
                      : "slide-hidden-left max-h-0"
                  }`}
                >
                  <AllocationChart
                    assets={assets}
                    selectedCategory={selectedCategory}
                    onCategoryChange={setSelectedCategory}
                    allocationData={allocationData}
                    showDetailView={true}
                  />
                </div>

                <div
                  className={`slide-transition ${
                    assets.length > 0
                      ? "slide-visible max-h-[500px] mt-0"
                      : "slide-hidden-left max-h-0"
                  }`}
                >
                  <RiskCard riskAssessment={riskAssessment} />
                </div>
              </div>

              {/* RIGHT — Add, List, Save */}
              <div className="space-y-6">
                <div
                  className={`slide-transition ${
                    showCards && assets.length > 0
                      ? "slide-visible max-h-[2000px] mt-0"
                      : "slide-hidden-right max-h-0"
                  }`}
                >
                  <AssetAddForm
                    remainingBudget={remainingBudget}
                    onAddAsset={handleAddAsset}
                    existingAssets={assets}
                    totalBudget={totalBudget}
                  />
                </div>

                {/* Asset List */}
                <div
                  className={`slide-transition ${
                    showCards && assets.length > 0
                      ? "slide-visible max-h-[1000px] mt-0"
                      : "slide-hidden-right max-h-0"
                  }`}
                >
                  <Card className="p-8 wj-card">
                    <div className="flex items-center justify-between mb-6">
                      <h3 className="text-foreground">
                        추가된 자산 ({assets.length})
                      </h3>
                      {/* 🔥 자산 관련 에러만 표시 */}
                      {error && error.includes("자산을 최소") && (
                        <div 
                          ref={assetListErrorRef}
                          className="text-sm text-status-danger ml-2"
                        >
                          {error}
                        </div>
                      )}
                    </div>

                  {assets.length > 0 ? (
                    <div className="space-y-3">
                      {assets.map((asset) => {
                        const typeLabel =
                          TYPE_LABELS[
                            asset.asset_type as keyof typeof TYPE_LABELS
                          ];

                        return (
                          <div
                            key={asset.id}
                            className="p-5 wj-card transition-all duration-200"
                          >
                            <div className="flex items-start justify-between">
                              <div className="flex-1">
                                <div className="flex items-center gap-2 mb-1">
                                  <p className="text-foreground">
                                    {asset.asset_name}
                                  </p>

                                  <Badge
                                    variant="secondary"
                                    className={
                                      asset.asset_type === "ST"
                                        ? "bg-wj-pastel-blue text-wj-blue"
                                        : asset.asset_type === "BD"
                                        ? "bg-wj-pastel-green text-wj-green"
                                        : asset.asset_type === "CH"
                                        ? "bg-wj-pastel-indigo text-wj-indigo"
                                        : "bg-wj-pastel-blue text-wj-blue"
                                    }
                                  >
                                    {typeLabel}
                                  </Badge>
                                </div>

                                {/* 금액 */}
                                <p className="text-sm text-muted-foreground">
                                  {/* 표시 금액 */}
                                  ₩{asset.amount.toLocaleString("ko-KR")}

                                  {/* 🔥 현금(CH)은 매입가/수량 표시 제거 */}
                                  {asset.asset_type !== "CH" && (
                                    <span className="text-xs text-muted-foreground ml-1">
                                      (
                                      {`매입가: ₩${asset.purchase_price.toLocaleString(
                                        "ko-KR"
                                      )} · 수량: ${asset.quantity}`}
                                      )
                                    </span>
                                  )}
                                </p>
                              </div>

                              <div className="flex gap-1">
                                <Button
                                  size="sm"
                                  variant="ghost"
                                  onClick={() => handleEdit(asset)}
                                >
                                  <Pencil className="h-4 w-4" />
                                </Button>

                                <Button
                                  size="sm"
                                  variant="ghost"
                                  onClick={() => handleDelete(asset.id)}
                                >
                                  <Trash2 className="h-4 w-4 text-status-danger" />
                                </Button>
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="text-center py-8 text-muted-foreground">
                      아직 추가된 자산이 없습니다
                    </div>
                  )}
                  </Card>
                </div>

                {/* Edit Dialog */}
                {editingAsset && (
                  <EditAssetDialog
                    asset={editingAsset}
                    open={editDialogOpen}
                    onOpenChange={setEditDialogOpen}
                    onSave={handleSaveEdit}
                    remainingBudget={remainingBudget}
                    existingAssets={assets}
                  />
                )}

                {/* Save Section */}
                <div
                  className={`slide-transition ${
                    showCards && assets.length > 0
                      ? "slide-visible max-h-[500px] mt-0"
                      : "slide-hidden-down max-h-0"
                  }`}
                >
                  <Card className="p-8 rounded-3xl bg-gradient-to-br from-green-500 to-emerald-600 text-white border-0 shadow-xl">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-white">
                        {mode === "edit" ? "포트폴리오 수정" : "포트폴리오 저장"}
                      </h3>
                      {/* 🔥 포트폴리오 이름 관련 에러만 표시 */}
                      {error && error.includes("이름") && (
                        <span 
                          ref={nameErrorRef}
                          className="text-sm text-[var(--status-danger)]/70 ml-2"
                        >
                          {error}
                        </span>
                      )}
                    </div>

                    <div className="space-y-4">
                      <label htmlFor="portfolio-name" className="text-white">
                        포트폴리오 이름
                      </label>

                      <Input
                        id="portfolio-name"
                        value={portfolioName}
                        onChange={(e) => {
                          setPortfolioName(e.target.value);
                        }}
                        placeholder="예: 안정형 포트폴리오"
                        className="mt-2 bg-white/20 border-white/30 text-white placeholder:text-white/80 rounded-2xl h-12"
                      />

                      <Button
                        onClick={handleSave}
                        className="w-full bg-[var(--brand-main-foreground)] text-[var(--status-success)] hover:opacity-90 rounded-2xl h-12"
                      >
                        {mode === "edit" ? "수정 완료" : "포트폴리오 저장"}
                      </Button>
                    </div>
                  </Card>
                </div>
              </div>
            </>
          )}
        </div>
    </div>
  );
}

export default PortfolioCreation;
