# SQLAlchemy models
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Integer, Enum, Date
from sqlalchemy.sql import func
from app.db.database import Base

class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(BigInteger, primary_key=True, autoincrement=True)  # PK
    user_id = Column(BigInteger, nullable=False)                   # 생성 사용자 ID
    name = Column(String(100), nullable=False)                     # 포트폴리오 이름

    # 생성/수정 시간 자동 처리
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PortfolioAssetList(Base):
    """
    포트폴리오 상세 자산 테이블
    - stock/bond/cash 개념이 아닌 실제 코드 기반
    """
    __tablename__ = "portfolio_asset_list"

    id = Column(BigInteger, primary_key=True, autoincrement=True)  # PK
    portfolio_id = Column(BigInteger, ForeignKey("portfolios.id"), nullable=False)

    # 신규 구조
    asset_code = Column(String(10), nullable=True)                   # 종목 코드
    asset_name = Column(String(100), nullable=True)                  # 자산 이름
    asset_type = Column(Enum("ST", "EF", "BD", "CH"), nullable=False)  # 자산 타입
    sector = Column(String(10), nullable=True)                  # 섹터 코드

    purchase_price = Column(BigInteger, nullable=False)              # 매입가
    quantity = Column(Integer, nullable=False)                       # 수량
    # 생성/수정 시간 자동 처리
    purchased_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    edited_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PortfolioMyData(Base):
    """
    마이데이터 연동 포트폴리오 테이블
    - 실제 계좌에서 연동된 자산 정보
    """
    __tablename__ = "portfolio_my_data"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    asset_code = Column(String(10), nullable=True)  # 현금인 경우 NULL
    asset_name = Column(String(100), nullable=False)
    purchase_price = Column(BigInteger, nullable=False)
    quantity = Column(Integer, nullable=False)
    linked_at = Column(DateTime, nullable=False, server_default=func.now())