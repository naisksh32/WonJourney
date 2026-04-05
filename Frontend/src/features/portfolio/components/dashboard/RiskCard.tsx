import { Card } from "antd";
import { AlertCircle } from "lucide-react";

interface RiskAssessment {
  level: string;
  description: string;
  breakdown: {
    주식: string;
    채권: string;
    현금: string;
  };
}

interface RiskCardProps {
  riskAssessment: RiskAssessment | null;
}

export function RiskCard({ riskAssessment }: RiskCardProps) {
  if (!riskAssessment) return null;

  return (
    <Card className="p-8 bg-gradient-to-br from-brand-main to-brand-sub2 text-white border-0 rounded-glass">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-12 h-12 bg-white/20 rounded-2xl flex items-center justify-center">
          <AlertCircle className="h-6 w-6 text-white" />
        </div>
        <h3 className="text-white">리스크 평가</h3>
      </div>

      <p className="text-white mb-3 text-lg">{riskAssessment.level}</p>
      <p className="text-sm text-white/95 leading-relaxed">
        {riskAssessment.description}
      </p>

      <div className="pt-4 border-t border-white/20 space-y-3">
        <p className="text-sm text-white">자산 구성:</p>

        <div className="grid grid-cols-3 gap-3">
          {["주식", "채권", "현금"].map((key) => (
            <div
              key={key}
              className="text-center p-3 bg-white/20 backdrop-blur-sm rounded-2xl"
            >
              <p className="text-xs text-white/90 mb-1">{key}</p>
              <p className="text-white">
                {riskAssessment.breakdown[key as "주식" | "채권" | "현금"]}%
              </p>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}

