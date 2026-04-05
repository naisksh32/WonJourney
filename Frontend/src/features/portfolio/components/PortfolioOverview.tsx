import { Card } from "antd";
import { TrendingUp, TrendingDown, Wallet, DollarSign } from "lucide-react";

import { Asset } from "@/features/portfolio/App";


interface PortfolioOverviewProps {
  assets: Asset[];
}

export function PortfolioOverview({ assets }: PortfolioOverviewProps) {
  const totalValue = assets.reduce((sum, asset) => sum + asset.currentValue, 0);
  const totalInvestment = assets.reduce((sum, asset) => sum + asset.purchasePrice, 0);
  const totalReturn = totalValue - totalInvestment;
  const returnPercentage = totalInvestment > 0 ? (totalReturn / totalInvestment) * 100 : 0;

  const stats = [
    {
      title: '총 자산',
      value: `₩${totalValue.toLocaleString('ko-KR')}`,
      icon: Wallet,
      color: 'text-[var(--wj-blue)]',
      bgColor: 'bg-accent',
    },
    {
      title: '총 투자금',
      value: `₩${totalInvestment.toLocaleString('ko-KR')}`,
      icon: DollarSign,
      color: 'text-[var(--wj-purple)]',
      bgColor: 'bg-accent',
    },
    {
      title: '총 수익',
      value: `₩${totalReturn.toLocaleString('ko-KR')}`,
      icon: totalReturn >= 0 ? TrendingUp : TrendingDown,
      color: totalReturn >= 0 ? 'text-market-positive' : 'text-market-negative',
      bgColor: totalReturn >= 0 ? 'bg-status-success' : 'bg-status-danger',
    },
    {
      title: '수익률',
      value: `${returnPercentage.toFixed(2)}%`,
      icon: totalReturn >= 0 ? TrendingUp : TrendingDown,
      color: totalReturn >= 0 ? 'text-market-positive' : 'text-market-negative',
      bgColor: totalReturn >= 0 ? 'bg-status-success' : 'bg-status-danger',
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {stats.map((stat, index) => (
        <Card key={index} className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 mb-1">{stat.title}</p>
              <p className={stat.color}>{stat.value}</p>
            </div>
            <div className={`p-3 rounded-full ${stat.bgColor}`}>
              <stat.icon className={`h-6 w-6 ${stat.color}`} />
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
