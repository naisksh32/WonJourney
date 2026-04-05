import { useState } from "react";

import { Card, Button, Badge, Table, Modal } from "antd";

import { Pencil, Trash2 } from "lucide-react";
import { PortfolioAsset } from "@/features/portfolio/types/portfolio";
import { EditAssetDialog } from "@/features/portfolio/components/EditAssetDialog";

interface AssetListProps {
  assets: PortfolioAsset[];
  onEdit: (asset: PortfolioAsset) => void;
  onDelete: (id: string) => void;
}

/* ============================================================
   WONJourney 전용 색상 배지 스타일
   ============================================================ */
const TYPE_STYLES = {
  주식: "bg-[var(--wj-1)] text-white",
  채권: "bg-[var(--wj-2)] text-white",
  부동산: "bg-[var(--wj-3)] text-white",
  현금: "bg-[var(--wj-4)] text-white",
  암호화폐: "bg-[var(--wj-5)] text-white",
  기타: "bg-muted text-muted-foreground",
};

export function AssetList({ assets, onEdit, onDelete }: AssetListProps) {
  const [editingAsset, setEditingAsset] = useState<PortfolioAsset | null>(null);
  const [deletingAssetId, setDeletingAssetId] = useState<string | null>(null);

  const handleEdit = (asset: PortfolioAsset) => {
    setEditingAsset(asset);
  };

  const handleSaveEdit = (updated: PortfolioAsset) => {
    onEdit(updated);
    setEditingAsset(null);
  };

  const handleDeleteConfirm = () => {
    if (deletingAssetId) {
      onDelete(deletingAssetId);
      setDeletingAssetId(null);
    }
  };

  return (
    <>
      <Card className="p-6 wj-card shadow-card">
        <h3 className="mb-4 font-semibold text-foreground">자산 목록</h3>

        <div className="overflow-x-auto">
          <Table>
            <TableHeader className="bg-muted">
              <TableRow>
                <TableHead>자산명</TableHead>
                <TableHead>유형</TableHead>
                <TableHead>수량</TableHead>
                <TableHead>매입가(₩)</TableHead>
                <TableHead>현재가(₩)</TableHead>
                <TableHead>수익(₩)</TableHead>
                <TableHead>수익률</TableHead>
                <TableHead>매입일</TableHead>
                <TableHead>관리</TableHead>
              </TableRow>
            </TableHeader>

            <TableBody>
              {assets.map((asset) => {
                // ===========================
                //    B 구조에서 정확한 계산
                // ===========================
                const invested = asset.quantity * asset.purchasePrice;
                const valuation = asset.quantity * asset.currentPrice;

                const profit = valuation - invested;
                const rate = invested > 0 ? (profit / invested) * 100 : 0;

                const profitColor =
                  profit >= 0
                    ? "text-[var(--brand-main)]"
                    : "text-[var(--destructive)]";

                const rateColor =
                  rate >= 0
                    ? "text-[var(--brand-main)]"
                    : "text-[var(--destructive)]";

                return (
                  <TableRow key={asset.id} className="hover:bg-surface-elevated">
                    <TableCell>{asset.asset_name}</TableCell>

                    <TableCell>
                      <Badge className={`wj-badge ${TYPE_STYLES[asset.asset_type]}`}>
                        {asset.asset_type}
                      </Badge>
                    </TableCell>

                    <TableCell>{asset.quantity.toLocaleString()}</TableCell>

                    <TableCell>
                      ₩{asset.purchasePrice.toLocaleString("ko-KR")}
                    </TableCell>

                    <TableCell>
                      ₩{asset.currentPrice.toLocaleString("ko-KR")}
                    </TableCell>

                    <TableCell className={profitColor}>
                      {profit >= 0 ? "+" : ""}
                      ₩{profit.toLocaleString("ko-KR")}
                    </TableCell>

                    <TableCell className={rateColor}>
                      {rate >= 0 ? "+" : ""}
                      {rate.toFixed(2)}%
                    </TableCell>

                    <TableCell>{asset.purchaseDate}</TableCell>

                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleEdit(asset)}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>

                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setDeletingAssetId(asset.id)}
                        >
                          <Trash2 className="h-4 w-4 text-[var(--destructive)]" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
      </Card>

      {/* ========== Edit Dialog ========== */}
      {editingAsset && (
        <EditAssetDialog
          asset={editingAsset}
          open={!!editingAsset}
          onOpenChange={(opened) => !opened && setEditingAsset(null)}
          onSave={handleSaveEdit}
        />
      )}

      {/* ========== Delete Dialog ========== */}
      <AlertDialog
        open={!!deletingAssetId}
        onOpenChange={(opened) => !opened && setDeletingAssetId(null)}
      >
        <AlertDialogContent className="wj-card shadow-card">
          <AlertDialogHeader>
            <AlertDialogTitle>자산 삭제</AlertDialogTitle>
            <AlertDialogDescription>
              이 자산을 삭제하시겠습니까?  
              이 작업은 되돌릴 수 없습니다.
            </AlertDialogDescription>
          </AlertDialogHeader>

          <AlertDialogFooter>
            <AlertDialogCancel>취소</AlertDialogCancel>

            <AlertDialogAction
              className="bg-[var(--destructive)] text-white hover:opacity-90"
              onClick={handleDeleteConfirm}
            >
              삭제
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
