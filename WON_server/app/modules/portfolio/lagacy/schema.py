from typing import List, Literal, Optional
from pydantic import BaseModel, Field

# -------------------------
#  포트폴리오 조회 (단일/대시보드)
# -------------------------
class PortfolioAsset(BaseModel):
    category: str = Field(..., description="카테고리(주식/채권/현금)")
    name: str = Field(..., description="상품명")
    price: int = Field(..., description="매입가")
    quantity: int = Field(..., description="수량")


class PortfolioInfo(BaseModel): # 일단 모두 Nullable 가정
    portfolio_id: int
    name: str
    total_budget: Optional[int] = None
    assets: List[PortfolioAsset]
    stock_amount: Optional[int] = None
    bond_amount: Optional[int] = None
    cash_amount: Optional[int] = None
    stock_pct: Optional[float] = None
    bond_pct: Optional[float] = None
    cash_pct: Optional[float] = None
    evaluation: Optional[str] = None


class PortfolioDetailResponse(BaseModel):
    status: Literal["success"] = "success"
    data: PortfolioInfo


# -------------------------
#  포트폴리오 생성/수정
# -------------------------
class PortfolioAssetInput(BaseModel):
    """
    포트폴리오 자산 입력 스키마
    """
    category: str = Field(..., description="자산 유형 (stock, bond, cash)")
    name: str = Field(..., description="상품명")
    price: int = Field(..., description="매입가")
    quantity: int = Field(..., description="수량")


class PortfolioCreateRequest(BaseModel):
    """
    포트폴리오 생성 요청 바디
    """
    portfolio_name: str = Field(..., description="포트폴리오 이름")
    total_budget: int = Field(..., description="총 예산(₩)")
    assets: List[PortfolioAssetInput] = Field(..., description="투자 자산 목록")
    risk_text: str = Field(..., description="LLM 리스크 평가 결과 텍스트")

class PortfolioCreateResponse(BaseModel):
    """
    포트폴리오 생성 응답 바디 (data 필드용)
    """
    portfolio_id: int
    user_id: int
    portfolio_name: str



class PortfolioUpdateRequest(BaseModel):
    """
    포트폴리오 수정 요청 바디
    - PATCH지만 v1에서는 전체 재전송(이름/예산/자산/리스크 텍스트)을 받는 형태로 구현
    """
    portfolio_name: str = Field(..., description="포트폴리오 이름")
    total_budget: int = Field(..., description="총 예산(₩)")
    assets: List[PortfolioAssetInput] = Field(..., description="투자 자산 목록")
    risk_text: str = Field(..., description="LLM 리스크 평가 결과 텍스트")


class PortfolioUpdateResponse(BaseModel):
    """
    포트폴리오 수정 응답 바디 (data 필드용)
    """
    portfolio_id: int
    user_id: int
    portfolio_name: str