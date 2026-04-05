import { useMemo, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button, Card, Checkbox, Modal, Tooltip, Empty } from "antd";
import { PlusCircle, Pencil, Trash2, Link, Loader2, Star } from "lucide-react";
import type { Portfolio } from "@/types/portfolio";
import { PortfolioCard } from "./PortfolioCard";
import { createPortfolioFromMyData, setDefaultPortfolio, getDefaultPortfolio } from "@/features/portfolio/api/portfolioApi";

interface PortfolioSelectorProps {
  portfolios: Portfolio[];
  selectedId: string;
  onSelect: (id: string) => void;
  onEdit: (p: Portfolio) => void;
  onDelete: (id: string) => void;
  currentValue?: number;
  returnRate?: number;
  isLoading?: boolean;
}

export function PortfolioSelector({
  portfolios,
  selectedId,
  onSelect,
  onEdit,
  onDelete,
  currentValue,
  returnRate,
  isLoading = false,
}: PortfolioSelectorProps) {
  const navigate = useNavigate();
  const [isLinkDialogOpen, setIsLinkDialogOpen] = useState(false);
  const [isTermsAgreed, setIsTermsAgreed] = useState(false);
  const [isLinking, setIsLinking] = useState(false);
  const [defaultPortfolioId, setDefaultPortfolioId] = useState<number | null>(null);

  const selectedPortfolio = portfolios.find((p) => p.id === selectedId);

  // 대표 포트폴리오는 useDefaultPortfolio 훅에서 관리하므로 여기서는 제거
  // 중복 호출 방지

  // 대표 포트폴리오 설정
  const handleSetDefault = async (portfolio: Portfolio) => {
    if (!portfolio.portfolio_id) return;
    
    try {
      await setDefaultPortfolio(portfolio.portfolio_id);
      setDefaultPortfolioId(portfolio.portfolio_id);
      // 대표 포트폴리오로 설정했으면 해당 포트폴리오를 선택
      if (portfolio.id !== selectedId) {
        onSelect(portfolio.id);
      }
    } catch (error) {
      console.error("대표 포트폴리오 설정 실패:", error);
      alert("대표 포트폴리오 설정에 실패했습니다.");
    }
  };

  // 마이데이터로 생성된 포트폴리오가 있는지 확인
  const hasMyDataPortfolio = portfolios.some((p) => p.name.includes("내 포트폴리오"));

  const handleLinkPortfolio = async () => {
    setIsLinking(true);

    try {
      // 5초 대기 (로딩 시뮬레이션)
      await new Promise((resolve) => setTimeout(resolve, 5000));

      // 포트폴리오 이름 생성
      const portfolioName = `내 포트폴리오 (${new Date().toLocaleDateString("ko-KR")} 연동)`;

      // 백엔드에서 모든 처리를 수행하고 포트폴리오 생성
      await createPortfolioFromMyData(portfolioName);

      alert("포트폴리오가 생성되었습니다!");

      // 페이지 새로고침하여 새 포트폴리오 반영
      window.location.reload();
    } catch (error: any) {
      console.error("포트폴리오 연동 실패:", error);
      const errorMessage = error.response?.data?.error?.description ||
                          error.response?.data?.message ||
                          "포트폴리오 연동에 실패했습니다.";
      alert(errorMessage);
    } finally {
      setIsLinking(false);
      setIsLinkDialogOpen(false);
      setIsTermsAgreed(false);
    }
  };

  // Sort portfolios so selected one appears first
  const sortedPortfolios = useMemo(() => {
    const selected = portfolios.find((p) => p.id === selectedId);
    const others = portfolios.filter((p) => p.id !== selectedId);

    return selected ? [selected, ...others] : portfolios;
  }, [portfolios, selectedId]);

  // 포트폴리오가 없는 경우
  if (portfolios.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 space-y-6">
        <Empty 
          description={
            <div className="text-center space-y-2">
              <p className="text-lg font-medium text-foreground">
                포트폴리오가 없습니다
              </p>
              <p className="text-sm text-muted-foreground">
                먼저 포트폴리오를 생성해주세요
              </p>
            </div>
          }
        />

        <div className="grid grid-cols-2 gap-3 w-full max-w-md">
          <Button
            type="primary"
            onClick={() => navigate('/app/portfolio/create')}
            icon={<PlusCircle className="h-4 w-4" />}
          >
            포트폴리오 생성하기
          </Button>
          <Button
            className="bg-status-success hover:bg-status-success/90 text-white"
            onClick={() => setIsLinkDialogOpen(true)}
            icon={<Link className="h-4 w-4" />}
          >
            내 포트폴리오 연동하기
          </Button>
        </div>

        {/* 포트폴리오 연동 Modal */}
        <Modal
          open={isLinkDialogOpen}
          onCancel={() => {
            if (!isLinking) {
              setIsLinkDialogOpen(false);
              setIsTermsAgreed(false);
            }
          }}
          onOk={handleLinkPortfolio}
          okText="연동하기"
          cancelText="취소"
          okButtonProps={{
            disabled: !isTermsAgreed || isLinking,
            className: isTermsAgreed ? "bg-status-success hover:bg-status-success/90 text-white" : "",
          }}
          cancelButtonProps={{ disabled: isLinking }}
          title="내 포트폴리오 연동하기"
          width={500}
        >
          {isLinking && (
            <div className="absolute inset-0 bg-background/80 backdrop-blur-sm flex items-center justify-center z-50 rounded-lg">
              <div className="flex flex-col items-center gap-3">
                <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-main)]" />
                <p className="text-sm font-medium">포트폴리오 연동 중...</p>
              </div>
            </div>
          )}

          <p className="mb-4">실제 계좌의 포트폴리오 정보를 연동하여 자동으로 가져올 수 있습니다.</p>

          <div className="space-y-4 py-4">
            {/* 마이데이터 이용 약관 */}
            <div className="rounded-lg border p-4 space-y-3">
              <h4 className="text-sm font-semibold text-foreground">
                마이데이터 이용 약관 (필수)
              </h4>
              <div className="text-xs text-muted-foreground space-y-2 max-h-40 overflow-y-auto">
                <p>
                  본 서비스는 마이데이터 서비스를 통해 고객님의 금융 정보를 수집합니다.
                </p>
                <p>
                  <strong>수집 항목:</strong> 계좌 잔액, 보유 종목, 평가 금액, 수익률 등
                </p>
                <p>
                  <strong>이용 목적:</strong> 포트폴리오 자동 생성 및 분석 서비스 제공
                </p>
                <p>
                  <strong>보유 기간:</strong> 회원 탈퇴 시까지 또는 동의 철회 시까지
                </p>
                <p className="text-status-danger">
                  본 약관에 동의하지 않을 경우 포트폴리오 연동 서비스를 이용하실 수 없습니다.
                </p>
              </div>
            </div>

            {/* 동의 체크박스 */}
            <div className="flex items-start space-x-3 rounded-lg border p-4 bg-accent/30">
              <Checkbox
                checked={isTermsAgreed}
                onChange={(e) => setIsTermsAgreed(e.target.checked)}
              />
              <label className="text-sm font-medium leading-none cursor-pointer select-none">
                마이데이터 이용 약관에 동의합니다
              </label>
            </div>
          </div>
        </Modal>
      </div>
    );
  }

  return (
    <div className="flex flex-col space-y-4">
      {/* Portfolio List Section */}
      <div className="space-y-3">
        <label className="text-sm font-medium" style={{ color: "var(--foreground)" }}>
          포트폴리오 목록
        </label>

        {/* Scrollable card list - max 3 visible */}
        <div className="space-y-2 overflow-y-auto portfolio-card-list" style={{ maxHeight: sortedPortfolios.length > 3 ? '330px' : 'auto' }}>
          {sortedPortfolios.map((portfolio) => (
            <PortfolioCard
              key={portfolio.id}
              portfolio={portfolio}
              isSelected={portfolio.id === selectedId}
              isDefault={portfolio.portfolio_id === defaultPortfolioId}
              onClick={() => onSelect(portfolio.id)}
              onSetDefault={() => handleSetDefault(portfolio)}
            />
          ))}
        </div>

        {/* Action buttons */}
        <div className={`grid ${hasMyDataPortfolio ? 'grid-cols-1' : 'grid-cols-2'} gap-2`}>
          <Button
            variant="outline"
            onClick={() => navigate('/app/portfolio/create')}
          >
            <PlusCircle className="h-4 w-4 mr-2" />
            새 포트폴리오 만들기
          </Button>
          {!hasMyDataPortfolio && (
            <Button
              className="bg-status-success hover:bg-status-success/90 text-white"
              onClick={() => setIsLinkDialogOpen(true)}
            >
              <Link className="h-4 w-4 mr-2" />
              내 포트폴리오 연동하기
            </Button>
          )}
        </div>
      </div>

      {/* 포트폴리오 연동 Modal */}
      <Modal
        open={isLinkDialogOpen}
        onCancel={() => {
          if (!isLinking) {
            setIsLinkDialogOpen(false);
            setIsTermsAgreed(false);
          }
        }}
        onOk={handleLinkPortfolio}
        okText="연동하기"
        cancelText="취소"
        okButtonProps={{
          disabled: !isTermsAgreed || isLinking,
          className: isTermsAgreed ? "bg-status-success hover:bg-status-success/90 text-white" : "",
        }}
        cancelButtonProps={{ disabled: isLinking }}
        title="내 포트폴리오 연동하기"
        width={500}
      >
        {isLinking && (
          <div className="absolute inset-0 bg-background/80 backdrop-blur-sm flex items-center justify-center z-50 rounded-lg">
            <div className="flex flex-col items-center gap-3">
              <Loader2 className="h-8 w-8 animate-spin text-primary" />
              <p className="text-sm font-medium">포트폴리오 연동 중...</p>
            </div>
          </div>
        )}

        <p className="mb-4">실제 계좌의 포트폴리오 정보를 연동하여 자동으로 가져올 수 있습니다.</p>

        <div className="space-y-4 py-4">
          {/* 마이데이터 이용 약관 */}
          <div className="rounded-lg border p-4 space-y-3">
            <h4 className="text-sm font-semibold text-foreground">
              마이데이터 이용 약관 (필수)
            </h4>
            <div className="text-xs text-muted-foreground space-y-2 max-h-40 overflow-y-auto">
              <p>
                본 서비스는 마이데이터 서비스를 통해 고객님의 금융 정보를 수집합니다.
              </p>
              <p>
                <strong>수집 항목:</strong> 계좌 잔액, 보유 종목, 평가 금액, 수익률 등
              </p>
              <p>
                <strong>이용 목적:</strong> 포트폴리오 자동 생성 및 분석 서비스 제공
              </p>
              <p>
                <strong>보유 기간:</strong> 회원 탈퇴 시까지 또는 동의 철회 시까지
              </p>
              <p className="text-status-danger">
                본 약관에 동의하지 않을 경우 포트폴리오 연동 서비스를 이용하실 수 없습니다.
              </p>
            </div>
          </div>

          {/* 동의 체크박스 */}
          <div className="flex items-start space-x-3 rounded-lg border p-4 bg-accent/30">
            <Checkbox
              checked={isTermsAgreed}
              onChange={(e) => setIsTermsAgreed(e.target.checked)}
            />
            <label className="text-sm font-medium leading-none cursor-pointer select-none">
              마이데이터 이용 약관에 동의합니다
            </label>
          </div>
        </div>
      </Modal>
    </div>
  );
}
