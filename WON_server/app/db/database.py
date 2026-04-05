from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings
import os

# SQL 쿼리 로깅은 환경 변수로 제어 (기본값: False)
# 개발 시에만 DB_ECHO=true로 설정하여 SQL 쿼리를 확인할 수 있음
db_echo = os.getenv("DB_ECHO", "false").lower() == "true"

# 연결 풀 설정: 백테스팅 등 장시간 작업 시 다른 요청이 블로킹되지 않도록 풀 크기 증가
engine = create_engine(
    settings.database_url, 
    echo=db_echo, 
    pool_pre_ping=True,  # 연결 전 ping으로 유효성 확인
    pool_size=10,  # 기본 연결 풀 크기
    max_overflow=20,  # 추가 연결 가능 수
    pool_timeout=60,  # 연결 대기 시간 (초) - 30초에서 60초로 증가
    pool_recycle=3600,  # 1시간마다 연결 재사용
    connect_args={
        "connect_timeout": 10,  # DB 연결 타임아웃 (초)
    }
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
