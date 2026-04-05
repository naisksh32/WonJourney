// src/types/portfolio.ts

// 백엔드 응답 타입
export interface PortfolioAsset {
  id: string;
  asset_code: string | null;
  asset_name: string;
  asset_type: "ST" | "EF" | "BD" | "CH";
  sector: string | null;
  purchase_price: number;
  quantity: number;
  purchased_at: string | null;
  amount: number; // quantity * purchase_price
}

export interface Portfolio {
  id: string;
  portfolio_id?: number;
  name: string;
  budget: number;
  assets: PortfolioAsset[];
  createdAt: string;
}

// API 요청 타입
export interface PortfolioAssetInput {
  asset_code?: string | null;
  asset_name?: string | null;
  asset_type: "ST" | "EF" | "BD" | "CH";
  sector?: string | null;
  purchase_price: number;
  quantity: number;
  purchased_at?: string | null;
}

export interface PortfolioRequest {
  portfolio_name: string;
  assets: PortfolioAssetInput[];
}
