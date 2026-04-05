// ===============================
// 📌 프론트에서 사용하는 자산 타입 (DB 컬럼명과 동일)
// ===============================
export interface PortfolioAsset {
  id: string;
  asset_code: string | null;
  asset_name: string;
  asset_type: "ST" | "EF" | "BD" | "CH";
  sector: string | null;
  purchase_price: number;
  quantity: number;
  purchased_at?: string | null;
  amount: number;
}

// ===============================
// 📌 백엔드 저장 요청 타입
// ===============================
export interface PortfolioRequest {
  portfolio_name: string;
  assets: {
    asset_code: string | null;
    asset_type: "ST" | "EF" | "BD" | "CH";
    sector: string | null;
    purchase_price: number;
    quantity: number;
    purchased_at: string | null;
  }[];
}

// ===============================
// 📌 매핑 함수 (프론트 → 백엔드)
// ===============================
export const mapFrontAssetToBackend = (asset: PortfolioAsset) => ({
  asset_code: asset.asset_code,
  asset_type: asset.asset_type,
  sector: asset.sector,
  purchase_price: asset.purchase_price,
  quantity: asset.quantity,
  purchased_at: asset.purchased_at ?? null,
});
