import { Card, Table, Skeleton } from "antd";
import { Loader2 } from "lucide-react";
import { AssetValue } from "@/features/portfolio/api/portfolioApi";

interface AssetStatusTableProps {
  assets: AssetValue[];
  isLoading?: boolean;
}

const ASSET_TYPE_LABELS: Record<string, string> = {
  ST: "주식",
  EF: "ETF",
  BD: "채권",
  CH: "현금",
};

export function AssetStatusTable({ assets, isLoading = false }: AssetStatusTableProps) {
  const columns = [
    {
      title: '유형',
      dataIndex: 'asset_type',
      key: 'asset_type',
      align: 'center' as const,
      render: (type: string) => ASSET_TYPE_LABELS[type] || type,
    },
    {
      title: '자산명',
      dataIndex: 'asset_name',
      key: 'asset_name',
    },
    {
      title: '평균 단가',
      dataIndex: 'purchase_price',
      key: 'purchase_price',
      align: 'right' as const,
      render: (price: number) => price.toLocaleString("ko-KR"),
    },
    {
      title: '수량',
      dataIndex: 'quantity',
      key: 'quantity',
      align: 'right' as const,
      render: (qty: number) => qty.toLocaleString("ko-KR"),
    },
    {
      title: '평가금액',
      dataIndex: 'current_amount',
      key: 'current_amount',
      align: 'right' as const,
      render: (amount: number) => amount.toLocaleString("ko-KR"),
    },
    {
      title: '수익률',
      dataIndex: 'return_rate',
      key: 'return_rate',
      align: 'right' as const,
      render: (rate: number) => (
        <span
          style={{
            color: rate >= 0 ? "var(--status-success)" : "var(--status-danger)",
            fontWeight: 'bold',
          }}
        >
          {rate >= 0 ? "+" : ""}
          {rate.toFixed(2)}%
        </span>
      ),
    },
  ];

  return (
    <div className="p-4">
      <h3 className="mb-6" style={{ color: "var(--foreground)" }}>
        자산별 현황
      </h3>

      {isLoading ? (
        <Skeleton active paragraph={{ rows: 5 }} />
      ) : (
        <Table
          columns={columns}
          dataSource={assets.map((asset, index) => ({ ...asset, key: index }))}
          pagination={false}
          locale={{
            emptyText: "자산이 없습니다",
          }}
        />
      )}
    </div>
  );
}

