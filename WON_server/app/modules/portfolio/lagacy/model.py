# SQLAlchemy models
from sqlalchemy import Column, BigInteger, String, DateTime, Float, Text, ForeignKey, Integer
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.database import Base

class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(BigInteger, primary_key=True, autoincrement=True) # PK
    user_id = Column(BigInteger, nullable=True)      # 생성 사용자 ID
    name = Column(String(100), nullable=True)        # 포트폴리오 이름
    total_budget = Column(BigInteger, nullable=True) # 총 예산 

    # ✅ 금액/비율 컬럼 (기본값 0)
    stock_amount = Column(BigInteger, nullable=False, default=0)  # 주식 총 합계
    bond_amount = Column(BigInteger, nullable=False, default=0)  # 채권 총 합계
    cash_amount = Column(BigInteger, nullable=False, default=0)  # 현금 총 합계

    stock_pct = Column(Float, nullable=False, default=0.0)        # 주식 퍼센트
    bond_pct = Column(Float, nullable=False, default=0.0)         # 채권 퍼센트
    cash_pct = Column(Float, nullable=False, default=0.0)         # 현금 퍼센트

    # ✅ 생성/수정 시간 자동 처리
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),   # INSERT 시점 자동
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),   # INSERT 시점 기본값
        onupdate=func.now(),         # UPDATE 시점 자동
    )
    evaluation = Column(Text, nullable=True)         # 포트폴리오 리스크 평가


class PortfolioAssetList(Base):
    __tablename__ = "PORTFOLIO_ASSET_LISTS"

    id = Column(BigInteger, primary_key=True, autoincrement=True) # PK
    portfolio_id = Column(BigInteger, nullable=True) # 소속 포트폴리오 ID
    category = Column(String(20), nullable=True)     # 자산 카테고리 - stock(주식) / bond(채권) / cash(현금)
    name = Column(String(255), nullable=True)        # 자산 이름
    price = Column(BigInteger, nullable=True)        # 자산 가격
    quantity = Column(Integer, nullable=True)        # 자산 수량
