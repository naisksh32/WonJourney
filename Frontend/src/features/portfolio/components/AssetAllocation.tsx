import { Card } from "antd";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import { PortfolioAsset } from "@/features/portfolio/types/portfolio";

interface AssetAllocationProps {
  assets: PortfolioAsset[];
}

// CSS 변수에서 색상 가져오기
const getColor = (varName: string, fallback: string): string => {
  if (typeof window !== 'undefined') {
    const value = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
    return value || fallback;
  }
  return fallback;
};

const COLORS = {
  주식: getColor('--wj-blue', '#3b82f6'),
  채권: getColor('--wj-green', '#10b981'),
  부동산: getColor('--wj-orange', '#f59e0b'),
  현금: getColor('--wj-indigo', '#6366f1'),
  암호화폐: getColor('--wj-purple', '#ec4899'),
  기타: getColor('--wj-purple', '#8b5cf6'),
};

export function AssetAllocation({ assets }: AssetAllocationProps) {
  // 📌 B 구조: 평가 금액 = currentPrice × quantity
  const allocationData = assets.reduce((acc, asset) => {
    const value = asset.currentPrice * asset.quantity;

    const existing = acc.find((item) => item.name === asset.asset_type);
    if (existing) {
      existing.value += value;
    } else {
      acc.push({ name: asset.asset_type, value });
    }
    return acc;
  }, [] as { name: string; value: number }[]);

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const { name, value } = payload[0];

      const total = allocationData.reduce((sum, a) => sum + a.value, 0);
      const percent = ((value / total) * 100).toFixed(1);

      return (
        <div className="wj-card p-3 shadow-md rounded-xl">
          <p className="text-sm font-medium">{name}</p>
          <p className="text-sm text-[var(--wj-blue)]">
            ₩{value.toLocaleString("ko-KR")}
          </p>
          <p className="text-xs text-muted-foreground">{percent}%</p>
        </div>
      );
    }
    return null;
  };

  return (
    <Card className="p-6 wj-card">
      <h3 className="mb-4 text-foreground">자산 배분</h3>

      <ResponsiveContainer width="100%" height={300}>
        <PieChart>
          <Pie
            data={allocationData}
            cx="50%"
            cy="50%"
            outerRadius={110}
            dataKey="value"
            labelLine={false}
            label={({ name, percent }) =>
              `${name} ${(percent * 100).toFixed(0)}%`
            }
          >
            {allocationData.map((entry, idx) => (
              <Cell
                key={`cell-${idx}`}
                fill={COLORS[entry.name as keyof typeof COLORS] || getColor('--wj-gray-400', '#94a3b8')}
              />
            ))}
          </Pie>
          <Tooltip content={<CustomTooltip />} />
        </PieChart>
      </ResponsiveContainer>

      {/* 색상 Legend */}
      <div className="mt-4 grid grid-cols-2 gap-2">
        {allocationData.map((entry, idx) => (
          <div key={idx} className="flex items-center gap-2">
            <div
              className="w-3 h-3 rounded-full"
              style={{
                backgroundColor:
                  COLORS[entry.name as keyof typeof COLORS] || getColor('--wj-gray-400', '#94a3b8'),
              }}
            />
            <span className="text-sm text-foreground">{entry.name}</span>
          </div>
        ))}
      </div>
    </Card>
  );
}
