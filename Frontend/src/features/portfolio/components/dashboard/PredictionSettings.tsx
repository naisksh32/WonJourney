import { Card, Button, Select, Tooltip } from "antd";
import { Loader2, TrendingUp } from "lucide-react";

interface PredictionSettingsProps {
  hasRun: boolean;
  predictionDays: number;
  onPredictionDaysChange: (days: number) => void;
  onPredict: () => void;
  isPredicting: boolean;
}

export function PredictionSettings({
  hasRun,
  predictionDays,
  onPredictionDaysChange,
  onPredict,
  isPredicting,
}: PredictionSettingsProps) {
  return (
    <Card 
      className={`p-6 mb-8 overflow-hidden ${!hasRun ? 'opacity-50 cursor-not-allowed' : ''}`}
    >
      <h3 className="text-lg font-semibold mb-4">예측 설정</h3>
      <div className="space-y-4">
        <div className="flex items-center gap-2 justify-between">
          <Tooltip title={!hasRun ? "백테스팅을 먼저 진행해주세요!" : ""}>
            <div className="flex items-center gap-2">
              <label className="text-sm font-medium">예측 기간:</label>
              <Select
                value={predictionDays.toString()}
                onChange={(value) => {
                  const days = parseInt(value);
                  onPredictionDaysChange(days);
                }}
                style={{ width: 128 }}
                disabled={!hasRun}
              >
                <Select.Option value="0">없음</Select.Option>
                <Select.Option value="30">1개월</Select.Option>
                <Select.Option value="90">1분기</Select.Option>
                <Select.Option value="365">1년</Select.Option>
              </Select>
            </div>
          </Tooltip>
          <Tooltip title={!hasRun ? "백테스팅을 먼저 진행해주세요!" : ""}>
            <Button
              onClick={onPredict}
              disabled={isPredicting || !hasRun}
              className="bg-gradient-to-r from-purple-500 to-blue-500 hover:from-purple-600 hover:to-blue-600 text-white"
            >
              {isPredicting ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  예측 중...
                </>
              ) : (
                <>
                  <TrendingUp className="h-4 w-4 mr-2" />
                  예측하기
                </>
              )}
            </Button>
          </Tooltip>
        </div>
      </div>
    </Card>
  );
}

