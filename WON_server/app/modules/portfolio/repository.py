# app/modules/portfolio/repository.py

from typing import Optional, List, Union
from sqlalchemy.orm import Session
from datetime import datetime

from app.modules.portfolio.model import Portfolio, PortfolioAssetList, PortfolioMyData


class PortfolioRepository:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _parse_purchased_at(value: Union[str, datetime, None], default_time: datetime) -> datetime:
        """
        purchased_at 값을 datetime으로 변환
        - None이면 default_time 사용
        - 문자열(날짜만)이면 default_time의 시간 부분 사용
        - 문자열(날짜+시간)이면 파싱
        - datetime이면 그대로 반환
        """
        if value is None:
            return default_time
        
        if isinstance(value, str):
            try:
                # ISO 형식 (YYYY-MM-DD 또는 YYYY-MM-DDTHH:MM:SS)
                if 'T' in value:
                    return datetime.fromisoformat(value.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD 형식 → 날짜는 입력값, 시간은 default_time 사용
                    date_part = datetime.strptime(value, "%Y-%m-%d").date()
                    return datetime.combine(date_part, default_time.time())
            except ValueError:
                return default_time
        
        return value

    # -------------------------
    #  조회
    # -------------------------
    def list_by_user(self, user_id: int) -> List[dict]:
        portfolios = (
            self.db.query(Portfolio)
            .filter(Portfolio.user_id == user_id)
            .order_by(Portfolio.updated_at.desc(), Portfolio.id.desc())
            .all()
        )
        return [
            {
                "portfolio_id": p.id,
                "name": p.name,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in portfolios
        ]

    def get_latest_by_user(self, user_id: int) -> Optional[Portfolio]:
        return (
            self.db.query(Portfolio)
            .filter(Portfolio.user_id == user_id)
            .order_by(Portfolio.updated_at.desc(), Portfolio.id.desc())
            .first()
        )

    def get_by_id_and_user(self, portfolio_id: int, user_id: int) -> Optional[Portfolio]:
        return (
            self.db.query(Portfolio)
            .filter(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
            .first()
        )

    def get_assets_by_portfolio(self, portfolio_id: int) -> List[PortfolioAssetList]:
        return (
            self.db.query(PortfolioAssetList)
            .filter(PortfolioAssetList.portfolio_id == portfolio_id)
            .all()
        )


    # -------------------------
    #  생성
    # -------------------------
    def create_portfolio(
        self,
        user_id: int,
        name: str,
        assets: List[dict],
    ) -> Portfolio:

        now = datetime.utcnow()

        portfolio = Portfolio(
            user_id=user_id,
            name=name,
            created_at=now,
            updated_at=now,
        )
        self.db.add(portfolio)
        self.db.flush()  # portfolio.id 확보

        # 자산 입력
        for a in assets:
            # 🔥 purchased_at 파싱: 날짜만 있으면 현재 시간 적용
            purchased_at_value = self._parse_purchased_at(a.get("purchased_at"), now)
            
            asset = PortfolioAssetList(
                portfolio_id=portfolio.id,
                asset_code=a.get("asset_code"),
                asset_name=a.get("asset_name"),
                asset_type=a["asset_type"],
                sector=a.get("sector"),
                purchase_price=a["purchase_price"],
                quantity=a["quantity"],
                purchased_at=purchased_at_value,
                edited_at=now,  # 🔥 생성 시에는 생성 시간으로 통일
            )
            self.db.add(asset)

        self.db.commit()
        self.db.refresh(portfolio)
        return portfolio


    # -------------------------
    #  수정
    # -------------------------
    def update_portfolio(
        self,
        portfolio_id: int,
        user_id: int,
        name: str,
        assets: List[dict],
    ) -> Optional[Portfolio]:

        portfolio = (
            self.db.query(Portfolio)
            .filter(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
            .one_or_none()
        )
        if portfolio is None:
            return None

        portfolio.name = name
        portfolio.updated_at = datetime.utcnow()

        # 🔥 기존 자산 조회 (purchased_at, edited_at 보존용)
        existing_assets = (
            self.db.query(PortfolioAssetList)
            .filter(PortfolioAssetList.portfolio_id == portfolio.id)
            .all()
        )
        
        # 기존 자산을 매칭 키로 저장 (asset_code + asset_name + asset_type)
        existing_map = {}
        for ea in existing_assets:
            key = f"{ea.asset_code}_{ea.asset_name}_{ea.asset_type}"
            existing_map[key] = {
                "purchased_at": ea.purchased_at,
                "edited_at": ea.edited_at,
                "purchase_price": ea.purchase_price,
                "quantity": ea.quantity,
            }

        # 기존 자산 삭제
        self.db.query(PortfolioAssetList).filter(
            PortfolioAssetList.portfolio_id == portfolio.id
        ).delete()

        now = datetime.utcnow()

        for a in assets:
            # 매칭 키 생성
            key = f"{a.get('asset_code')}_{a.get('asset_name')}_{a['asset_type']}"
            
            # 기존 자산이면 purchased_at, edited_at 체크
            if key in existing_map:
                existing = existing_map[key]
                purchased_at_value = existing["purchased_at"]
                
                # 🔥 잉여금 특별 처리: 기존 금액에 새 금액 합산
                if a.get("asset_name") == "잉여금" and a["asset_type"] == "CH":
                    new_price = existing["purchase_price"] + a["purchase_price"]
                    new_quantity = 1  # 잉여금은 항상 수량 1
                    is_modified = True  # 잉여금이 추가되면 무조건 수정으로 간주
                else:
                    # 일반 자산: 프론트엔드에서 이미 합산 처리되어 전달됨
                    new_price = a["purchase_price"]
                    new_quantity = a["quantity"]
                    
                    # 자산 내용이 변경되었는지 확인
                    is_modified = (
                        existing["purchase_price"] != new_price or
                        existing["quantity"] != new_quantity
                    )
                
                # 수정되었으면 현재 시간, 아니면 기존 시간 유지
                edited_at_value = now if is_modified else existing["edited_at"]
            else:
                # 새 자산
                purchased_at_value = self._parse_purchased_at(a.get("purchased_at"), now)
                edited_at_value = now
                new_price = a["purchase_price"]
                new_quantity = a["quantity"]
            
            asset = PortfolioAssetList(
                portfolio_id=portfolio.id,
                asset_code=a.get("asset_code"),
                asset_name=a.get("asset_name"),
                asset_type=a["asset_type"],
                sector=a.get("sector"),
                purchase_price=new_price,  # 🔥 잉여금이면 합산된 금액
                quantity=new_quantity,
                purchased_at=purchased_at_value,
                edited_at=edited_at_value,  # 🔥 실제 수정된 경우만 갱신
            )
            self.db.add(asset)

        self.db.commit()
        self.db.refresh(portfolio)
        return portfolio


    # -------------------------
    #  삭제
    # -------------------------
    def delete_portfolio(
        self,
        portfolio_id: int,
        user_id: int,
    ) -> bool:
        portfolio = (
            self.db.query(Portfolio)
            .filter(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
            .one_or_none()
        )
        
        if portfolio is None:
            return False

        # 자산 먼저 삭제
        self.db.query(PortfolioAssetList).filter(
            PortfolioAssetList.portfolio_id == portfolio.id
        ).delete()

        # 포트폴리오 삭제
        self.db.delete(portfolio)
        self.db.commit()
        return True

    # -------------------------
    #  마이데이터 연동
    # -------------------------
    def get_my_data_assets(self, user_id: int) -> List[PortfolioMyData]:
        """사용자의 연동된 자산 목록 조회"""
        return (
            self.db.query(PortfolioMyData)
            .filter(PortfolioMyData.user_id == user_id)
            .order_by(PortfolioMyData.linked_at.desc())
            .all()
        )