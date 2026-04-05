import { Button } from "antd";
import { BarChart3, ArrowLeft, Share2, FileText } from "lucide-react";

interface PortfolioHeaderProps {
  lastUpdated: Date | null;
  isAnalysisMode: boolean;
  onShareLink: () => void;
  onGeneratePDF: () => void;
  onToggleAnalysisMode: () => void;
}

export function PortfolioHeader({
  lastUpdated,
  isAnalysisMode,
  onShareLink,
  onGeneratePDF,
  onToggleAnalysisMode,
}: PortfolioHeaderProps) {
  return (
    <div className="mb-8">
      <div className="flex items-center justify-end">
        {isAnalysisMode && (
          <Button className="flex items-center gap-2" onClick={onToggleAnalysisMode} icon={<ArrowLeft className="h-4 w-4" />}>
            대시보드
          </Button>
        )}
      </div>
    </div>
  );
}

