# app/modules/portfolio/schema.py
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

# -------------------------
#  조회용 스키마
# -------------------------
class PortfolioAsset(BaseModel):
    asset_code: Optional[str] = Field(None, description="종목 코드")
    asset_name: Optional[str] = Field(None, description="자산 이름")
    asset_type: str = Field(..., description="자산 타입(ST/EF/BD/CH)")
    sector: Optional[str] = Field(None, description="섹터")
    purchase_price: int = Field(..., description="매입가")
    quantity: int = Field(..., description="수량")
    purchased_at: Optional[str] = Field(None, description="매입일 YYYY-MM-DD")
    listing_date: Optional[str] = Field(None, description="상장일 YYYY-MM-DD")

class PortfolioInfo(BaseModel):
    portfolio_id: int
    name: str
    assets: List[PortfolioAsset]

class PortfolioDetailResponse(BaseModel):
    status: Literal["success"] = "success"
    data: PortfolioInfo

# 목록 조회용 스키마
class PortfolioListItem(BaseModel):
    portfolio_id: int
    name: str
    created_at: Optional[str] = None

class PortfolioListResponse(BaseModel):
    status: Literal["success"] = "success"
    data: List[PortfolioListItem]

# -------------------------
#  생성/수정 요청 스키마
# -------------------------
class PortfolioAssetInput(BaseModel):
    asset_code: Optional[str] = None
    asset_name: Optional[str] = None
    asset_type: str
    sector: Optional[str] = None
    purchase_price: int
    quantity: int
    purchased_at: Optional[str] = None

class PortfolioCreateRequest(BaseModel):
    portfolio_name: str
    assets: List[PortfolioAssetInput]

class PortfolioCreateResponse(BaseModel):
    portfolio_id: int
    user_id: int
    portfolio_name: str

class PortfolioUpdateRequest(BaseModel):
    portfolio_name: str
    assets: List[PortfolioAssetInput]

class PortfolioUpdateResponse(BaseModel):
    portfolio_id: int
    user_id: int
    portfolio_name: str

# -------------------------
#  마이데이터 연동 스키마
# -------------------------
class MyDataAsset(BaseModel):
    asset_code: Optional[str] = None
    asset_name: str
    purchase_price: int
    quantity: int
    linked_at: str

class MyDataAssetsResponse(BaseModel):
    status: Literal["success"] = "success"
    data: List[MyDataAsset]

class CreatePortfolioFromMyDataRequest(BaseModel):
    portfolio_name: str