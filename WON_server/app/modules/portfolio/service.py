# app/modules/portfolio/service.py

from typing import Optional, Dict, Any, List
from redis.asyncio import Redis
import logging

from app.modules.portfolio.repository import PortfolioRepository
from app.modules.portfolio.schema import (
    PortfolioCreateRequest,
    PortfolioCreateResponse,
    PortfolioUpdateRequest,
    PortfolioUpdateResponse,
    PortfolioAsset,
    PortfolioInfo,
    PortfolioListItem,
    MyDataAsset,
)
from app.core.error_codes import ERRORS
from app.utils.response import raise_app_error
from app.utils.performance import measure_time
from app.utils.logging_utils import log_request, log_success, log_error, log_warning

logger = logging.getLogger(__name__)


class PortfolioService:
    def __init__(self, repo: PortfolioRepository, backtest_service=None, redis: Optional[Redis] = None):
        self.repo = repo
        self.backtest_service = backtest_service
        self.redis = redis

    # ------------------------------------------------
    # 목록 조회
    # ------------------------------------------------
    async def get_portfolio_list(self, user_id: int) -> list[Dict[str, Any]]:
        portfolios = self.repo.list_by_user(user_id)
        return portfolios

    # ------------------------------------------------
    # 단건 조회
    # ------------------------------------------------
    async def get_portfolio_detail(
        self,
        user_id: int,
        portfolio_id: Optional[int] = None,
    ) -> Dict[str, Any]:

        # ID 없으면 최신 포트폴리오
        if portfolio_id is not None:
            portfolio = self.repo.get_by_id_and_user(portfolio_id, user_id)
        else:
            portfolio = self.repo.get_latest_by_user(user_id)

        if portfolio is None:
            raise_app_error("PF-404")

        # 자산 조회
        rows = self.repo.get_assets_by_portfolio(portfolio.id)

        # 자산별 상장일 정보 조회 (IN 쿼리로 최적화)
        asset_codes = [r.asset_code for r in rows if r.asset_code]
        listing_dates = {}
        if asset_codes:
            try:
                # market DB 직접 조회 (순환 의존성 방지)
                from app.modules.market import model as market_models
                # IN 쿼리로 한 번에 조회 (개별 쿼리 대신)
                market_assets = self.repo.db.query(market_models.AssetInfo).filter(
                    market_models.AssetInfo.asset_code.in_(asset_codes)
                ).all()
                
                for market_asset in market_assets:
                    if market_asset.asset_code and market_asset.listing_date:
                        listing_dates[market_asset.asset_code] = market_asset.listing_date.isoformat()
            except Exception as e:
                log_warning("PortfolioService", "Market DB 조회 실패", error=str(e))

        assets = [
            PortfolioAsset(
                asset_code=r.asset_code,
                asset_name=r.asset_name,
                asset_type=r.asset_type,
                sector=r.sector,
                purchase_price=r.purchase_price,
                quantity=r.quantity,
                purchased_at=str(r.purchased_at) if r.purchased_at else None,
                listing_date=listing_dates.get(r.asset_code) if r.asset_code else None,
            )
            for r in rows
        ]

        info = PortfolioInfo(
            portfolio_id=portfolio.id,
            name=portfolio.name,
            assets=assets,
        )

        return info.model_dump()

    # ------------------------------------------------
    # 생성
    # ------------------------------------------------
    async def create_portfolio(
        self,
        user_id: int,
        payload: PortfolioCreateRequest,
    ) -> PortfolioCreateResponse:

        assets = [a.model_dump() for a in payload.assets]

        portfolio = self.repo.create_portfolio(
            user_id=user_id,
            name=payload.portfolio_name,
            assets=assets,
        )

        # 대표 포트폴리오가 없으면 새로 생성한 포트폴리오를 대표로 설정
        if self.redis:
            default_portfolio_id = await self.get_default_portfolio_id(user_id)
            if not default_portfolio_id:
                try:
                    await self.set_default_portfolio(user_id, portfolio.id)
                    logger.debug(f"[포트폴리오 생성] 첫 포트폴리오이므로 자동으로 대표 포트폴리오로 설정 (ID: {portfolio.id})")
                except Exception as e:
                    log_warning("PortfolioService", "대표 포트폴리오 자동 설정 실패", error=str(e))

        return PortfolioCreateResponse(
            portfolio_id=portfolio.id,
            user_id=user_id,
            portfolio_name=portfolio.name,
        )

    # ------------------------------------------------
    # 대표 포트폴리오 설정/조회
    # ------------------------------------------------
    async def set_default_portfolio(self, user_id: int, portfolio_id: int) -> None:
        """대표 포트폴리오 설정 (Redis에 저장)"""
        if not self.redis:
            return
        
        # 포트폴리오가 해당 사용자의 것인지 확인
        portfolio = self.repo.get_by_id_and_user(portfolio_id, user_id)
        if not portfolio:
            raise_app_error("PF-404")
        
        # Redis에 저장 (영구 저장)
        key = f"user:{user_id}:default_portfolio"
        try:
            await self.redis.set(key, str(portfolio_id))
        except Exception as e:
            print(f"대표 포트폴리오 저장 실패: {e}")

    async def get_default_portfolio_id(self, user_id: int) -> Optional[int]:
        """대표 포트폴리오 ID 조회 (Redis에서)"""
        if not self.redis:
            return None
        
        key = f"user:{user_id}:default_portfolio"
        try:
            portfolio_id_str = await self.redis.get(key)
            if portfolio_id_str:
                return int(portfolio_id_str)
        except Exception as e:
            log_warning("PortfolioService", "대표 포트폴리오 조회 실패", error=str(e))
        
        return None

    # ------------------------------------------------
    # 수정
    # ------------------------------------------------
    async def update_portfolio(
        self,
        user_id: int,
        portfolio_id: int,
        payload: PortfolioUpdateRequest,
    ) -> PortfolioUpdateResponse:

        assets = [a.model_dump() for a in payload.assets]

        portfolio = self.repo.update_portfolio(
            portfolio_id=portfolio_id,
            user_id=user_id,
            name=payload.portfolio_name,
            assets=assets,
        )

        if portfolio is None:
            raise_app_error(ERRORS["PF-404"])

        return PortfolioUpdateResponse(
            portfolio_id=portfolio.id,
            user_id=user_id,
            portfolio_name=portfolio.name,
        )

    # ------------------------------------------------
    # 삭제
    # ------------------------------------------------
    async def delete_portfolio(
        self,
        user_id: int,
        portfolio_id: int,
    ) -> None:
        # 삭제 전에 대표 포트폴리오인지 확인
        default_portfolio_id = await self.get_default_portfolio_id(user_id)
        is_default = (default_portfolio_id == portfolio_id)
        
        # 포트폴리오 삭제
        success = self.repo.delete_portfolio(
            portfolio_id=portfolio_id,
            user_id=user_id,
        )

        if not success:
            raise_app_error("PF-404")
        
        # 대표 포트폴리오가 삭제된 경우, 최근 수정된 포트폴리오를 대표로 설정
        if is_default and self.redis:
            latest_portfolio = self.repo.get_latest_by_user(user_id)
            if latest_portfolio:
                try:
                    await self.set_default_portfolio(user_id, latest_portfolio.id)
                    logger.debug(f"[포트폴리오 삭제] 대표 포트폴리오가 삭제되어 최근 수정된 포트폴리오(ID: {latest_portfolio.id})를 대표로 설정")
                except Exception as e:
                    log_warning("PortfolioService", "대표 포트폴리오 자동 설정 실패", error=str(e))
            else:
                # 포트폴리오가 없으면 대표 포트폴리오 정보 삭제
                try:
                    key = f"user:{user_id}:default_portfolio"
                    await self.redis.delete(key)
                    logger.debug(f"[포트폴리오 삭제] 모든 포트폴리오가 삭제되어 대표 포트폴리오 정보 제거")
                except Exception as e:
                    log_warning("PortfolioService", "대표 포트폴리오 정보 삭제 실패", error=str(e))

    # ------------------------------------------------
    # 마이데이터 연동
    # ------------------------------------------------
    async def get_my_data_assets(self, user_id: int) -> List[MyDataAsset]:
        """사용자의 마이데이터 연동 자산 조회"""
        assets = self.repo.get_my_data_assets(user_id)

        return [
            MyDataAsset(
                asset_code=asset.asset_code,
                asset_name=asset.asset_name,
                purchase_price=asset.purchase_price,
                quantity=asset.quantity,
                linked_at=asset.linked_at.isoformat() if asset.linked_at else "",
            )
            for asset in assets
        ]

    async def create_portfolio_from_my_data(self, user_id: int, portfolio_name: str) -> PortfolioCreateResponse:
        """마이데이터에서 포트폴리오 생성 (유저당 하나만 생성 가능)"""

        # 0. 이미 마이데이터로 생성된 포트폴리오가 있는지 확인
        existing_portfolios = self.repo.list_by_user(user_id)
        for portfolio in existing_portfolios:
            # 포트폴리오 이름에 "내 포트폴리오"가 포함되어 있으면 이미 연동된 것으로 판단
            if "내 포트폴리오" in portfolio["name"]:
                raise_app_error("PF-501", "이미 마이데이터로 생성된 포트폴리오가 있습니다. 기존 포트폴리오를 삭제 후 다시 연동해주세요.")

        # 1. 마이데이터 자산 조회
        my_data_assets = self.repo.get_my_data_assets(user_id)

        if not my_data_assets:
            raise_app_error("PF-501", "연동된 자산이 없습니다.")

        # 2. market 데이터베이스에서 자산 정보 조회
        from app.modules.market import model as market_models

        portfolio_assets = []

        for my_asset in my_data_assets:
            asset_code = my_asset.asset_code

            # asset_code가 없으면 현금 (CH)
            if not asset_code:
                portfolio_assets.append({
                    "asset_code": None,
                    "asset_name": my_asset.asset_name,  # 마이데이터 이름 그대로
                    "asset_type": "CH",
                    "sector": None,
                    "purchase_price": my_asset.purchase_price,
                    "quantity": my_asset.quantity,
                    "purchased_at": None,
                })
                continue

            # asset_code가 있으면 market DB에서 조회
            try:
                market_asset = self.repo.db.query(market_models.AssetInfo).filter(
                    market_models.AssetInfo.asset_code == asset_code
                ).first()

                if market_asset:
                    # 자산 타입 매핑 (market DB의 asset_type을 포트폴리오 asset_type으로 변환)
                    db_asset_type = market_asset.asset_type

                    # asset_type 매핑
                    if db_asset_type == "EF":
                        portfolio_asset_type = "EF"
                    elif db_asset_type == "BD":
                        portfolio_asset_type = "BD"
                    elif db_asset_type == "ST":
                        portfolio_asset_type = "ST"
                    else:
                        # 기타 (예: ETF, ETN 등)은 기본값으로 주식
                        portfolio_asset_type = "ST"

                    # sector_code가 있으면 사용 (주식), 없으면 sector 사용 (ETF/채권)
                    sector_value = market_asset.sector_code if market_asset.sector_code else market_asset.sector

                    portfolio_assets.append({
                        "asset_code": asset_code,
                        "asset_name": market_asset.asset_name,  # market DB의 정확한 이름
                        "asset_type": portfolio_asset_type,
                        "sector": sector_value,  # sector_code 우선, 없으면 sector 사용
                        "purchase_price": my_asset.purchase_price,
                        "quantity": my_asset.quantity,
                        "purchased_at": None,
                    })
                else:
                    # market DB에 없으면 기본값으로 주식 처리
                    portfolio_assets.append({
                        "asset_code": asset_code,
                        "asset_name": my_asset.asset_name,  # 마이데이터 이름 사용
                        "asset_type": "ST",
                        "sector": None,
                        "purchase_price": my_asset.purchase_price,
                        "quantity": my_asset.quantity,
                        "purchased_at": None,
                    })
            except Exception as e:
                log_warning("PortfolioService", "자산 정보 조회 실패", asset_code=asset_code, error=str(e))
                # 조회 실패 시에도 포트폴리오 생성 계속 진행
                portfolio_assets.append({
                    "asset_code": asset_code,
                    "asset_name": my_asset.asset_name,
                    "asset_type": "ST",
                    "sector": None,
                    "purchase_price": my_asset.purchase_price,
                    "quantity": my_asset.quantity,
                    "purchased_at": None,
                })

        # 3. 포트폴리오 생성
        portfolio = self.repo.create_portfolio(
            user_id=user_id,
            name=portfolio_name,
            assets=portfolio_assets,
        )

        # 대표 포트폴리오가 없으면 새로 생성한 포트폴리오를 대표로 설정
        if self.redis:
            default_portfolio_id = await self.get_default_portfolio_id(user_id)
            if not default_portfolio_id:
                try:
                    await self.set_default_portfolio(user_id, portfolio.id)
                    logger.debug(f"[포트폴리오 생성] 첫 포트폴리오이므로 자동으로 대표 포트폴리오로 설정 (ID: {portfolio.id})")
                except Exception as e:
                    log_warning("PortfolioService", "대표 포트폴리오 자동 설정 실패", error=str(e))

        return PortfolioCreateResponse(
            portfolio_id=portfolio.id,
            user_id=user_id,
            portfolio_name=portfolio.name,
        )

    # ------------------------------------------------
    # 대표 포트폴리오 설정/조회
    # ------------------------------------------------
    async def set_default_portfolio(self, user_id: int, portfolio_id: int) -> None:
        """대표 포트폴리오 설정 (Redis에 저장)"""
        if not self.redis:
            return
        
        # 포트폴리오가 해당 사용자의 것인지 확인
        portfolio = self.repo.get_by_id_and_user(portfolio_id, user_id)
        if not portfolio:
            raise_app_error("PF-404")
        
        # Redis에 저장 (영구 저장)
        key = f"user:{user_id}:default_portfolio"
        try:
            await self.redis.set(key, str(portfolio_id))
        except Exception as e:
            print(f"대표 포트폴리오 저장 실패: {e}")

    async def get_default_portfolio_id(self, user_id: int) -> Optional[int]:
        """대표 포트폴리오 ID 조회 (Redis에서)"""
        if not self.redis:
            return None
        
        key = f"user:{user_id}:default_portfolio"
        try:
            portfolio_id_str = await self.redis.get(key)
            if portfolio_id_str:
                return int(portfolio_id_str)
        except Exception as e:
            log_warning("PortfolioService", "대표 포트폴리오 조회 실패", error=str(e))
        
        return None
