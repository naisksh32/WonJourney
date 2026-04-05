from typing import Optional, List

from sqlalchemy.orm import Session
from app.db.database import get_db
from datetime import datetime

from app.modules.portfolio.model import (
    Portfolio,
    PortfolioAssetList,
    # PortfolioBacktesting,  # ← 아직 모델이 없음 -> 추후 백테스팅 추가하면 주석 해제
)


class PortfolioRepository:
    def __init__(self, db: Session):
        self.db = db


    # -------------------------
    #  포트폴리오 조회
    # -------------------------

    def list_by_user(self, user_id: int) -> List[dict]:
        """
        사용자의 모든 포트폴리오 목록 조회 (최신 생성일 기준)
        """
        portfolios = (
            self.db.query(Portfolio)
            .filter(Portfolio.user_id == user_id)
            .order_by(Portfolio.created_at.desc(), Portfolio.id.desc())
            .all()
        )

        # 변환 후 반환
        return [
            {
                "portfolio_id": p.id,
                "name": p.name,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in portfolios
        ] 

    def get_latest_by_user(self, user_id: int) -> Optional[Portfolio]:
        """
        해당 사용자의 가장 최근 포트폴리오 1개 반환
        """
        return (
            self.db.query(Portfolio)
            .filter(Portfolio.user_id == user_id)
            .order_by(Portfolio.updated_at.desc(), Portfolio.id.desc())
            .first()
        )

    def get_by_id_and_user(self, portfolio_id: int, user_id: int) -> Optional[Portfolio]:
        """
        특정 포트폴리오 1건 (사용자 소유 검증 포함)
        """
        return (
            self.db.query(Portfolio)
            .filter(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
            .first()
        )

    def get_assets_by_portfolio(self, portfolio_id: int) -> List[PortfolioAssetList]:
        """
        포트폴리오에 속한 자산 목록 조회
        """
        return (
            self.db.query(PortfolioAssetList)
            .filter(PortfolioAssetList.portfolio_id == portfolio_id)
            .all()
        )



    # -------------------------
    #  포트폴리오 생성/수정
    # -------------------------

    def create_portfolio(
        self,
        user_id: int,
        name: str,
        total_budget: int,
        stock_amount: int,
        bond_amount: int,
        cash_amount: int,
        stock_pct: float,
        bond_pct: float,
        cash_pct: float,
        evaluation: Optional[str],
        assets: List[dict],
    ) -> Portfolio:
        """
        ✅ 새 포트폴리오 + 자산 리스트 생성
        - amount / pct 값은 Service 에서 계산해서 넘어온 걸 그대로 저장
        - created_at / updated_at 은 DB/ORM 이 자동 채움
        """
        now = datetime.utcnow() # UTC로 저장 -> 로컬 시간으로 계산해서 변환해서 보여줌

        portfolio = Portfolio(
            user_id=user_id,
            name=name,
            total_budget=total_budget,
            stock_amount=stock_amount,
            bond_amount=bond_amount,
            cash_amount=cash_amount,
            stock_pct=stock_pct,
            bond_pct=bond_pct,
            cash_pct=cash_pct,
            evaluation=evaluation,
            created_at=now,
            updated_at=now,
        )
        self.db.add(portfolio)
        self.db.flush()  # portfolio.id 확보

        # Portfolio 구성에 담긴 자산 리스트 생성
        for a in assets:
            asset = PortfolioAssetList(
                portfolio_id=portfolio.id,
                category=a["category"],
                name=a["name"],
                price=a["price"],
                quantity=a["quantity"],
            )
            self.db.add(asset)

        self.db.commit()
        self.db.refresh(portfolio)  # created_at / updated_at 최신값 반영
        return portfolio

    def update_portfolio(
        self,
        portfolio_id: int,
        user_id: int,
        name: str,
        total_budget: int,
        stock_amount: int,
        bond_amount: int,
        cash_amount: int,
        stock_pct: float,
        bond_pct: float,
        cash_pct: float,
        evaluation: Optional[str],
        assets: Optional[List[dict]],
    ) -> Optional[Portfolio]:
        """
        포트폴리오 수정
        - user_id 로 소유권 검증
        - amount/pct 갱신
        - assets 가 넘어오면 기존 자산 삭제 후 재구성
        - updated_at 은 onupdate=func.now() 로 자동 갱신
        """
        portfolio: Optional[Portfolio] = (
            self.db.query(Portfolio)
            .filter(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
            .one_or_none()
        )

        if portfolio is None:
            return None

        # 기본 필드 업데이트
        portfolio.name = name
        portfolio.total_budget = total_budget
        portfolio.stock_amount = stock_amount
        portfolio.bond_amount = bond_amount
        portfolio.cash_amount = cash_amount
        portfolio.stock_pct = stock_pct
        portfolio.bond_pct = bond_pct
        portfolio.cash_pct = cash_pct
        portfolio.evaluation = evaluation
        portfolio.updated_at = datetime.utcnow()

        # 자산 목록이 넘어온 경우에만 재구성
        if assets is not None:
            # 기존 자산 삭제
            self.db.query(PortfolioAssetList).filter(
                PortfolioAssetList.portfolio_id == portfolio.id
            ).delete()

            # 새 자산 삽입
            for a in assets:
                asset = PortfolioAssetList(
                    portfolio_id=portfolio.id,
                    category=a["category"],
                    name=a["name"],
                    price=a["price"],
                    quantity=a["quantity"],
                )
                self.db.add(asset)

        # commit 하면 onupdate=func.now() 로 updated_at 변경
        self.db.commit()
        self.db.refresh(portfolio)
        return portfolio