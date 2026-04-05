# backend/app/modules/test/router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import Table, Column, Integer, String, MetaData, text  # text 추가!
from sqlalchemy.ext.declarative import declarative_base
from redis.asyncio import Redis
from datetime import datetime

from app.db.database import get_db, engine
from app.db.redis_client import get_redis

router = APIRouter(prefix="/test", tags=["Test"])

# === MetaData + Table ===
metadata = MetaData()

testtable = Table(
    "testtable",
    metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column("name", String, nullable=False)
)

# === ORM 매핑 클래스 ===
Base = declarative_base()

class TestTable(Base):
    __table__ = testtable  # 컬럼 중복 정의 금지!

# === 엔드포인트 ===
@router.get("/db")
def test_db_connection_and_data(db: Session = Depends(get_db)):
    try:
        # 1. DB 버전 확인 (text() 필수!)
        result = db.execute(text("SELECT version();")).fetchone()
        db_version = result[0] if result else "Unknown"

        # 2. testtable 데이터 조회
        test_data = db.query(TestTable).all()
        data_list = [{"id": item.id, "name": item.name} for item in test_data]

        return {
            "status": "success",
            "message": "DB 연결 및 testtable 조회 성공!",
            "db_version": db_version,
            "testtable_count": len(data_list),
            "testtable_data": data_list
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB 오류: {str(e)}")


@router.get("/redis")
async def test_redis_connection(redis: Redis = Depends(get_redis)):
    """
    Redis 연결 테스트 API
    
    - Redis 연결 상태 확인
    - Set/Get 테스트
    - TTL 테스트
    - 서버 정보 조회
    """
    try:
        # 1. PING 테스트
        ping_result = await redis.ping()
        
        # 2. Set/Get 테스트
        test_key = "test:connection"
        test_value = f"Connected at {datetime.now().isoformat()}"
        
        await redis.setex(test_key, 60, test_value)  # 60초 TTL
        retrieved_value = await redis.get(test_key)
        ttl = await redis.ttl(test_key)
        
        # 3. Redis 서버 정보
        info = await redis.info("server")
        redis_version = info.get("redis_version", "Unknown")
        
        # 4. 키 개수 확인
        db_size = await redis.dbsize()
        
        return {
            "status": "success",
            "message": "✅ Redis 연결 성공!",
            "connection": {
                "ping": "PONG" if ping_result else "FAIL",
                "redis_version": redis_version,
            },
            "test_data": {
                "key": test_key,
                "set_value": test_value,
                "get_value": retrieved_value,
                "ttl_seconds": ttl,
            },
            "statistics": {
                "total_keys": db_size,
            }
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"❌ Redis 연결 실패: {str(e)}"
        )


@router.get("/redis/keys")
async def list_redis_keys(redis: Redis = Depends(get_redis)):
    """
    Redis에 저장된 모든 키 목록 조회
    (개발 환경 전용 - 프로덕션에서는 사용 주의)
    """
    try:
        # 모든 키 조회 (SCAN 사용하는 것이 더 안전하지만, 테스트용으로 KEYS 사용)
        keys = await redis.keys("*")
        
        # 각 키의 타입과 TTL 정보
        key_info = []
        for key in keys[:50]:  # 최대 50개만 표시
            key_type = await redis.type(key)
            ttl = await redis.ttl(key)
            
            key_info.append({
                "key": key,
                "type": key_type,
                "ttl": ttl if ttl > 0 else "no expiration"
            })
        
        return {
            "status": "success",
            "total_keys": len(keys),
            "showing": len(key_info),
            "keys": key_info
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Redis 키 조회 실패: {str(e)}"
        )


@router.delete("/redis/sessions")
async def clear_all_sessions(redis: Redis = Depends(get_redis)):
    """
    모든 세션 삭제 (테스트용)
    ⚠️ 개발 환경 전용 - 프로덕션에서는 절대 사용 금지!
    """
    try:
        # session:* 패턴의 모든 키 조회
        session_keys = await redis.keys("session:*")
        
        if not session_keys:
            return {
                "status": "success",
                "message": "삭제할 세션이 없습니다.",
                "deleted_count": 0
            }
        
        # 모든 세션 키 삭제
        deleted_count = await redis.delete(*session_keys)
        
        return {
            "status": "success",
            "message": f"✅ {deleted_count}개의 세션을 삭제했습니다.",
            "deleted_count": deleted_count,
            "deleted_keys": session_keys
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"세션 삭제 실패: {str(e)}"
        )


@router.delete("/redis/key/{key}")
async def delete_redis_key(key: str, redis: Redis = Depends(get_redis)):
    """
    특정 Redis 키 삭제 (테스트용)
    ⚠️ 개발 환경 전용
    """
    try:
        result = await redis.delete(key)
        
        if result:
            return {
                "status": "success",
                "message": f"✅ 키 '{key}'를 삭제했습니다.",
                "deleted": True
            }
        else:
            return {
                "status": "success",
                "message": f"❌ 키 '{key}'가 존재하지 않습니다.",
                "deleted": False
            }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"키 삭제 실패: {str(e)}"
        )


@router.delete("/redis/all")
async def clear_all_redis_data(redis: Redis = Depends(get_redis)):
    """
    Redis의 모든 데이터 삭제 (위험!)
    ⚠️⚠️⚠️ 개발 환경 전용 - 프로덕션에서는 절대 사용 금지!
    """
    try:
        await redis.flushdb()
        
        return {
            "status": "success",
            "message": "⚠️ Redis의 모든 데이터를 삭제했습니다.",
            "warning": "이 작업은 되돌릴 수 없습니다!"
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Redis 초기화 실패: {str(e)}"
        )