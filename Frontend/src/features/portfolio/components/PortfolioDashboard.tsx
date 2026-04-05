import { useState, useEffect, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { Card, Modal, message } from "antd";
import { getPortfolioById } from "@/features/portfolio/api/portfolioApi";

import { Portfolio } from "@/features/portfolio/App";
import {
  PortfolioSelector,
  AllocationChart,
  AssetStatusTable,
  PortfolioHeader,
  PortfolioInfoCard,
} from "@/features/portfolio/components/dashboard";

import { usePortfolioContext } from "@/features/portfolio/contexts/PortfolioContext";
import { usePortfolioData } from "@/features/portfolio/hooks/usePortfolioData";
import { useDefaultPortfolio } from "@/features/portfolio/hooks/useDefaultPortfolio";

interface PortfolioDashboardProps {
  portfolios: Portfolio[];
  onDeletePortfolio: (id: string) => void;
}

export function PortfolioDashboard({ portfolios, onDeletePortfolio }: PortfolioDashboardProps) {
  const navigate = useNavigate();
  // 모든 context 값 한 번에 가져오기
  const { assetValues: contextAssetValues, portfolioValue: contextPortfolioValue, hasPortfolioData } = usePortfolioContext();

  const [selectedPortfolioId, setSelectedPortfolioId] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<"전체" | "주식" | "ETF" | "채권" | "현금">("전체");
  const [detailedPortfolios, setDetailedPortfolios] = useState<Map<string, Portfolio>>(new Map());

  // 포트폴리오 삭제 핸들러
  const handleDeletePortfolio = async (id: string) => {
    const portfolio = portfolios.find((p) => p.id === id);
    if (!portfolio) return;

    Modal.confirm({
      title: "포트폴리오 삭제",
      content: "정말로 이 포트폴리오를 삭제하시겠습니까? 이 작업은 되돌릴 수 없습니다.",
      okText: "삭제",
      cancelText: "취소",
      okType: "danger",
      onOk: async () => {
        try {
          const wasDefault = portfolio.portfolio_id === defaultPortfolioId;
          
          await onDeletePortfolio(id);
          
          // 대표 포트폴리오가 삭제된 경우, 새로운 대표 포트폴리오 정보를 다시 가져오기
          if (wasDefault) {
            await refreshDefaultPortfolio();
          }
          
          // 삭제 후 남은 포트폴리오 중 첫 번째를 선택하여 대시보드 표시
          const remaining = portfolios.filter((p) => p.id !== id);
          if (remaining.length > 0) {
            setSelectedPortfolioId(remaining[0].id);
          } else {
            setSelectedPortfolioId("");
          }
          
          message.success("포트폴리오가 삭제되었습니다!");
        } catch (error) {
          console.error("포트폴리오 삭제 실패:", error);
          message.error("포트폴리오 삭제에 실패했습니다.");
        }
      },
    });
  };

  // 선택된 포트폴리오 찾기 (상세 정보가 있으면 사용, 없으면 기본 정보만)
  const basePortfolio = portfolios.find((p) => p.id === selectedPortfolioId);
  const selectedPortfolio = basePortfolio 
    ? (detailedPortfolios.get(selectedPortfolioId) || basePortfolio)
    : undefined;
  
  // 선택된 포트폴리오의 상세 정보 로드 (지연 로딩)
  useEffect(() => {
    if (!selectedPortfolioId || !basePortfolio?.portfolio_id) return;
    
    // 이미 상세 정보가 있으면 스킵
    if (detailedPortfolios.has(selectedPortfolioId)) return;
    
    // 상세 정보가 없고 assets가 비어있으면 로드
    if (basePortfolio.assets.length === 0) {
      getPortfolioById(basePortfolio.portfolio_id)
        .then((detailed) => {
          setDetailedPortfolios((prev) => {
            const newMap = new Map(prev);
            newMap.set(selectedPortfolioId, detailed);
            return newMap;
          });
        })
        .catch((error) => {
          console.error("포트폴리오 상세 정보 로드 실패:", error);
        });
    }
  }, [selectedPortfolioId, basePortfolio, detailedPortfolios]);

  // 커스텀 훅 사용 (모든 훅은 조건부 return 이전에 호출)
  const { defaultPortfolioId, handleSetDefault, initializeSelectedPortfolio, refreshDefaultPortfolio } = useDefaultPortfolio();
  const { isLoading, isRefreshing, lastUpdated, handleRefresh } = usePortfolioData({ selectedPortfolio });

  // 자산 배분 데이터 (ST/EF/BD/CH → 주식/채권/현금 변환) - 조건부 return 이전에 호출
  const allocationData = useMemo(() => {
    if (!selectedPortfolio) return [];
    return selectedPortfolio.assets.reduce((acc, asset) => {
      let label = "";
      if (asset.asset_type === "ST" || asset.asset_type === "EF") label = "주식";
      else if (asset.asset_type === "BD") label = "채권";
      else if (asset.asset_type === "CH") label = "현금";

      const existing = acc.find((item) => item.name === label);
      if (existing) existing.value += asset.amount;
      else acc.push({ name: label, value: asset.amount });

      return acc;
    }, [] as { name: string; value: number }[]);
  }, [selectedPortfolio?.assets]);

  // 포트폴리오 변경 시 카테고리 리셋
  useEffect(() => {
    setSelectedCategory("전체");
  }, [selectedPortfolioId]);

  // 포트폴리오 목록이 로드되면 초기 선택 (대표 포트폴리오 우선)
  useEffect(() => {
    if (portfolios.length > 0 && !selectedPortfolioId) {
      initializeSelectedPortfolio(portfolios, selectedPortfolioId, setSelectedPortfolioId, hasPortfolioData);
    }
  }, [portfolios.length, selectedPortfolioId, hasPortfolioData, initializeSelectedPortfolio]);

  // 분석 모드 토글 핸들러 - 별도 분석 페이지로 이동
  const handleToggleAnalysisMode = () => {
    if (!selectedPortfolio?.portfolio_id) return;
    // 분석 페이지로 이동
    navigate(`/app/portfolio/analysis/${selectedPortfolio.portfolio_id}`);
  };

  // 공유링크 생성
  const handleShareLink = () => {
    if (!selectedPortfolio?.portfolio_id) return;
    const currentUrl = window.location.href;
    const shareUrl = `${currentUrl.split("?")[0]}?share=true`;
    navigator.clipboard.writeText(shareUrl).then(() => {
      alert("공유 링크가 클립보드에 복사되었습니다!");
    }).catch(() => {
      alert("링크 복사에 실패했습니다.");
    });
  };

  // 수정 페이지로 이동
  const handleEditPortfolio = (portfolio: Portfolio) => {
    if (portfolio.portfolio_id) {
      navigate(`/app/portfolio/edit/${portfolio.portfolio_id}`);
    }
  };

  // 포트폴리오가 없을 때
  if (!selectedPortfolio) {
    return (
      <div className="container mx-auto p-6">
        <Card className="p-12 wj-card">
          <PortfolioSelector
            portfolios={portfolios}
            selectedId={selectedPortfolioId}
            onSelect={setSelectedPortfolioId}
            onEdit={handleEditPortfolio}
            onDelete={handleDeletePortfolio}
            currentValue={contextPortfolioValue?.currentValue}
            returnRate={contextPortfolioValue?.returnRate}
            isLoading={isLoading}
          />
        </Card>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-8">
      <PortfolioHeader
        lastUpdated={lastUpdated}
        isAnalysisMode={false}
        onShareLink={handleShareLink}
        onGeneratePDF={() => {}}
        onToggleAnalysisMode={handleToggleAnalysisMode}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="w-full space-y-6">
          <PortfolioInfoCard
            portfolio={selectedPortfolio}
            defaultPortfolioId={defaultPortfolioId}
            isLoading={isLoading}
            isRefreshing={isRefreshing}
            currentValue={contextPortfolioValue?.currentValue}
            returnRate={contextPortfolioValue?.returnRate}
            lastUpdated={lastUpdated}
            onSetDefault={handleSetDefault}
            onEdit={handleEditPortfolio}
            onDelete={handleDeletePortfolio}
            onRefresh={handleRefresh}
          />

          <Card className="p-8 wj-card">
            <PortfolioSelector
              portfolios={portfolios}
              selectedId={selectedPortfolioId}
              onSelect={setSelectedPortfolioId}
              onEdit={handleEditPortfolio}
              onDelete={handleDeletePortfolio}
              currentValue={contextPortfolioValue?.currentValue}
              returnRate={contextPortfolioValue?.returnRate}
              isLoading={isLoading}
            />
          </Card>
        </div>

        <div className="space-y-6">
          <AllocationChart
            assets={selectedPortfolio.assets}
            selectedCategory={selectedCategory}
            onCategoryChange={setSelectedCategory}
            allocationData={allocationData}
            showDetailView={true}
            isLoading={isLoading}
            onToggleAnalysisMode={handleToggleAnalysisMode}
          />
        </div>
      </div>

      <div className="mt-6">
        <AssetStatusTable assets={contextAssetValues} isLoading={isLoading} />
      </div>

    </div>
  );
}

export default PortfolioDashboard;
