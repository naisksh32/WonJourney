from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


class User(Base):
    __tablename__ = "USERS"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    email = Column(String(320), nullable=True)
    name = Column(String(50), nullable=True)
    oauth_provider = Column(String(20), nullable=True)
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    agreed_at = Column(DateTime, nullable=True)
    role = Column(String(20), nullable=True)



class UserSession(Base):
    __tablename__ = "USER_SESSIONS"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(String(40), nullable=False)
    user_id = Column(BigInteger, nullable=True)
    expired_at = Column(DateTime, nullable=True)

