from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Integer
from sqlalchemy.sql import func
from app.db.database import Base


class Theme(Base):
    """관심 산업 테마"""
    __tablename__ = "themes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(50), nullable=False, unique=True)


class StockTheme(Base):
    """주식 테마"""
    __tablename__ = "stock_themes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    asset_code = Column(String(10), nullable=True)
    asset_name = Column(String(100), nullable=True)
    theme_code = Column(String(10), nullable=True)
    theme = Column(String(50), nullable=True)
    keyword_id = Column(String(10), nullable=True, index=True)  # keyword_id로 조회
    keyword = Column(String(50), nullable=True, index=True)  # keyword로 조회


class UserInterest(Base):
    """사용자 관심 산업"""
    __tablename__ = "user_interests"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("USERS.id"), nullable=True, index=True)  # 인덱스 추가
    theme_keyword = Column(BigInteger, ForeignKey("themes.id"), nullable=True)
    created_at = Column(
        DateTime,
        nullable=True,
        server_default=func.current_timestamp(),
    )
