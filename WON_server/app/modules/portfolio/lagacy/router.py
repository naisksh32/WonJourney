from typing import Optional

from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.session_handler import get_current_user
from app.modules.portfolio.repository import PortfolioRepository
from app.modules.portfolio.service import PortfolioService
from app.modules.portfolio.schema import (
    PortfolioCreateRequest,
    PortfolioCreateResponse,
    PortfolioUpdateRequest,
    PortfolioUpdateResponse,
    PortfolioDetailResponse,
)
from app.modules.backtesting.service import BacktestingService
from app.utils.response import success

# main.py 에서 prefix="/api/v1/portfolios" 를 붙이고 있다면 여기서는 prefix 없이 둬도 됨
router = APIRouter(tags=["Portfolio"])


# -------------------------
#  의존성 주입용 Service 팩토리
# -------------------------
def get_portfolio_service(
    db: Session = Depends(get_db),
) -> PortfolioService:
    """
    PortfolioService 의존성 생성기
    - 엔드포인트에서 직접 PortfolioRepository(...) 생성하지 않고
      FastAPI 의존성 주입을 통해 사용하도록 함
    """
    repo = PortfolioRepository(db)
    backtest_service = BacktestingService(db)
    return PortfolioService(repo=repo, backtest_service=backtest_service)


# -------------------------
#  대시보드 조회
# -------------------------
@router.get(
    "/dashboard",
    status_code=status.HTTP_200_OK,
    summary="포트폴리오 대시보드 조회",
)
async def get_portfolio_dashboard(
    portfolio_id: Optional[int] = Query(
        default=None,
        description="선택된 포트폴리오 ID (없으면 가장 최근 포트폴리오 기준)",
    ),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),  # ✅ 의존성 주입
):
    """
    - portfolio_id 없으면: 해당 사용자의 가장 최근 포트폴리오 기준 대시보드
    - portfolio_id 있으면: 해당 포트폴리오 기준 대시보드
    """
    data = await service.get_dashboard_data(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
        window="12m",
    )
    return success(data)


# -------------------------
#  포트폴리오 단건 조회 (기본: 최신)
# -------------------------
@router.get(
    "",
    response_model=PortfolioDetailResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "AUTH-401 session_invalid"},
        404: {"description": "PF-404 portfolio_not_found"},
        500: {"description": "PF-500 detail_load_failed / PF-501 internal_error"},
    },
)
async def get_latest_portfolio(
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    [옵션] 포트폴리오 ID 없이 호출 시 → 가장 최근 포트폴리오 조회
    ex) GET /api/v1/portfolios
    """
    data = await service.get_portfolio_detail(
        user_id=current_user["user_id"],
        portfolio_id=None,
    )
    return success(data)


# -------------------------
#  포트폴리오 단건 조회 (ID 지정)
# -------------------------
@router.get(
    "/{portfolio_id}",
    response_model=PortfolioDetailResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "AUTH-401 session_invalid"},
        404: {"description": "PF-404 portfolio_not_found"},
        500: {"description": "PF-500 detail_load_failed / PF-501 internal_error"},
    },
)
async def get_portfolio_by_id(
    portfolio_id: int = Path(..., description="포트폴리오 ID"),
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    포트폴리오 단건 상세 조회
    ex) GET /api/v1/portfolios/{portfolio_id}
    """
    data = await service.get_portfolio_detail(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
    )
    return success(data)


# -------------------------
#  포트폴리오 생성
# -------------------------
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="포트폴리오 생성",
)
async def create_portfolio(
    payload: PortfolioCreateRequest,
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    사용자가 입력한 포트폴리오 정보를 생성합니다.
    - Session-Id → user_id 매핑은 get_current_user에서 처리
    """
    result: PortfolioCreateResponse = await service.create_portfolio(
        user_id=current_user["user_id"],
        payload=payload,
    )

    # Pydantic v2: model_dump()
    return success(data=result.model_dump())


# -------------------------
#  포트폴리오 수정
# -------------------------
@router.patch(
    "/{portfolio_id}",
    status_code=status.HTTP_200_OK,
    summary="포트폴리오 수정",
)
async def update_portfolio(
    portfolio_id: int = Path(..., description="수정할 포트폴리오 ID"),
    payload: PortfolioUpdateRequest = ...,
    current_user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    사용자의 기존 포트폴리오를 수정합니다.
    - user_id + portfolio_id 조합으로 소유권 검증
    """
    result: PortfolioUpdateResponse = await service.update_portfolio(
        user_id=current_user["user_id"],
        portfolio_id=portfolio_id,
        payload=payload,
    )

    return success(data=result.model_dump())
