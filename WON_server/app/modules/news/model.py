# SQLAlchemy models
from sqlalchemy import Column, BigInteger, String, DateTime, Text, JSON, Enum, ForeignKey, Index
from sqlalchemy.sql import func
from app.db.database import Base
import enum


class AnswerEnum(str, enum.Enum):
    O = "O"
    X = "X"


class News(Base):
    """뉴스 기사 테이블"""
    __tablename__ = "news"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    keyword = Column(String(100), nullable=True, index=True)  # 관심 산업 키워드와 매칭 (industry에서 변경)
    news = Column(JSON, nullable=True)  # JSON 형태의 뉴스 데이터
    created_at = Column(
        DateTime,
        nullable=True,
        server_default=func.current_timestamp(),
    )
    title = Column(String(255), nullable=True)
    body = Column(Text, nullable=True)  # longtext
    url = Column(Text, nullable=True)  # text
    summary = Column(Text, nullable=True)
    background = Column(Text, nullable=True)
    thinking_about = Column(Text, nullable=True)  # context_1, context_2에서 변경
    question = Column(Text, nullable=True)  # question_1, question_2에서 변경
    answer = Column(Enum(AnswerEnum), nullable=True)  # enum('O','X')
    commentary = Column(Text, nullable=True)  # 새로 추가


class SentimentEnum(str, enum.Enum):
    """감성 분석 결과 Enum"""
    NEGATIVE = "0"  # 부정
    NEUTRAL = "1"   # 중립
    POSITIVE = "2"  # 긍정


class NewsSentiment(Base):
    """뉴스 감성 분석 결과 테이블"""
    __tablename__ = "news_sentiment"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    news_id = Column(BigInteger, ForeignKey("news.id"), nullable=False, index=True)  # 뉴스 ID
    company_name = Column(Text, nullable=False)  # 기업명 (text 타입)
    sentiment = Column(Enum(SentimentEnum), nullable=False)  # 감성 분석 결과: enum('0','1','2')
    created_at = Column(
        DateTime,
        nullable=True,
        server_default=func.current_timestamp(),
    )
    updated_at = Column(
        DateTime,
        nullable=True,
        onupdate=func.current_timestamp(),
    )

    # 뉴스 ID와 기업명의 조합은 유일해야 함 (같은 뉴스에 같은 기업이 중복되지 않도록)
    __table_args__ = (
        Index('idx_news_company', 'news_id', 'company_name', unique=True),
    )
