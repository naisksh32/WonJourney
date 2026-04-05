import { Card } from "antd";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import { PortfolioAsset } from "@/features/portfolio/types/portfolio";

interface PerformanceChartProps {
  assets: PortfolioAsset[];
}

export function PerformanceChart({ assets }: PerformanceChartProps) {
  const performanceData = assets.map((asset) => {
    const profit = asset.currentPrice - asset.purchasePrice;
    const profitRate = ((profit / asset.purchasePrice) * 100).toFixed(1);

    return {
      name:
        asset.asset_name.length > 10
          ? asset.asset_name.substring(0, 10) + "..."
          : asset.asset_name,
      profit,
      profitRate,
    };
  });

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0];

      return (
        <div className="wj-card shadow-card px-4 py-3 rounded-card text-foreground">
          <p className="text-sm font-medium mb-1">{label}</p>

          <p className="text-sm text-[var(--brand-main)] font-semibold">
            수익: ₩{data.value.toLocaleString("ko-KR")}
          </p>

          <p className="text-xs text-muted-foreground mt-1">
            수익률: {data.payload.profitRate}%
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <Card className="p-6 wj-card shadow-card">
      <h3 className="mb-4 text-foreground font-medium">자산별 수익</h3>

      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={performanceData}>
          <CartesianGrid strokeDasharray="3 3" className="opacity-40" />

          <XAxis
            dataKey="name"
            tick={{
              fontSize: 12,
              fill: "var(--muted-foreground)",
            }}
          />

          <YAxis
            tick={{
              fontSize: 12,
              fill: "var(--muted-foreground)",
            }}
          />

          <Tooltip content={<CustomTooltip />} />

          {/* 브랜드 컬러 기반 바 색상 */}
          <Bar
            dataKey="profit"
            fill="var(--brand-main)"
            radius={[10, 10, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}
