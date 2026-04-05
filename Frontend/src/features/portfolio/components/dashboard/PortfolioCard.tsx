import { Portfolio } from "@/features/portfolio/types/portfolio";

interface PortfolioCardProps {
  portfolio: Portfolio;
  isSelected: boolean;
  isDefault?: boolean;
  onClick: () => void;
  onSetDefault: () => void;
}

export function PortfolioCard({
  portfolio,
  isSelected,
  isDefault = false,
  onClick,
  onSetDefault,
}: PortfolioCardProps) {
  return (
    <div
      className={`p-3 cursor-pointer transition-all duration-200 rounded-md border-2 ${
        isSelected
          ? "bg-brand-main/10 border-[var(--brand-main)]/30 hover:border-[var(--brand-main)] hover:shadow-md"
          : "border-[var(--border)] hover:border-[var(--brand-main)] hover:bg-[var(--brand-main)]/5 hover:shadow-md"
      }`}
      onClick={onClick}
    >
      <div className="flex items-center justify-between gap-2">
        <p className={`flex-1 truncate ${isSelected ? "text-brand-main font-medium" : "text-foreground"}`}>
          {portfolio.name}
        </p>
        <div className="flex items-center gap-2 flex-shrink-0">
          {isDefault && (
            <span className="text-xs px-2 py-1 bg-[var(--wj-pastel-yellow)] rounded-full text-[var(--wj-yellow)]">
              대표
            </span>
          )}
          {isSelected && (
            <span className="text-xs px-2 py-1 bg-brand-main/20 rounded-full text-brand-main">
              선택됨
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
