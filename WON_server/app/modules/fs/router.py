from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import logging

from app.db.database import get_db
from app.utils.response import success 
from app.utils.logging_utils import log_request, log_success, log_error

# FS 모듈 종속성
from .service import FSService 
# 💡 fs/schema.py 파일에 정의된 Pydantic 스키마를 임포트합니다.
from . import schema as fs_schemas 

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Financial Statements"])


# 💡 Dependency Injection (DI): Service 인스턴스 주입 헬퍼
def get_fs_service(db: Session = Depends(get_db)):
    """DB 세션을 사용하여 FSService 인스턴스를 생성하고 반환합니다."""
    return FSService(db)


# ---------------------------
# 🔍 1. 종목 검색 자동 완성 API (/fs/search)
# ---------------------------
@router.get(
    "/search",
    # 💡 응답 스키마 명시
    response_model=List[fs_schemas.FsSearchAsset]
)
def search_stock_autocomplete(
    term: str,
    # ⭐️ Service 계층을 주입받아 사용합니다.
    service: FSService = Depends(get_fs_service)
):
    """
    검색어(term)를 받아 종목명/코드로 부분 일치 검색 결과를 반환합니다.
    """
    log_request("FSRouter", "GET /search", term=term)
    
    # 2글자 미만은 검색하지 않도록 제한합니다. (Service 내부에서도 처리 가능)
    if not term or len(term) < 2:
        return []

    try:
        # ⭐️ Service 계층에 검색 로직 위임 (Repository 직접 호출 제거)
        results = service.search_asset_autocomplete(term=term)
        log_success("FSRouter", "종목 검색", result_count=len(results))
        return results
    except Exception as e:
        log_error("FSRouter", "종목 검색", e)
        return []


# ---------------------------
# 🏷️ 2. 기업 테마 조회 API (/fs/themes?company_name=...)
# ⚠️ {dart_no}보다 먼저 정의해야 함 (FastAPI는 경로를 순서대로 매칭)
# ---------------------------
@router.get("/themes")
def get_company_themes(
    company_name: str = None,
    asset_code: str = None,
    service: FSService = Depends(get_fs_service)
):
    """
    기업명 또는 asset_code로 테마 키워드 목록을 조회합니다.
    """
    log_request("FSRouter", "GET /themes", company_name=company_name, asset_code=asset_code)
    
    try:
        themes = service.get_company_themes(company_name, asset_code)
        log_success("FSRouter", "테마 조회", result_count=len(themes))
        return success({"themes": themes, "total": len(themes)})
    except Exception as e:
        log_error("FSRouter", "테마 조회", e)
        return success({"themes": [], "total": 0})


# ---------------------------
# 📈 3. 재무제표 상세 데이터 조회 API (/fs/{dart_no})
# ---------------------------
@router.get(
    "/{dart_no}",
    # 💡 응답 스키마 명시
    response_model=fs_schemas.FsVisualizationData 
)
def get_financial_visualization(
    dart_no: str,
    service: FSService = Depends(get_fs_service)
):
    """
    DART 번호에 해당하는 재무제표 데이터를 조회, 가공하여 시각화 형식으로 반환합니다.
    """
    log_request("FSRouter", "GET /{dart_no}", dart_no=dart_no)
    
    try:
        # Service 계층에 모든 데이터 획득 및 가공 로직 위임
        data = service.get_financial_data_for_visualization(dart_no)
        log_success("FSRouter", "재무제표 조회", has_data=bool(data))
        return data
    except Exception as e:
        log_error("FSRouter", "재무제표 조회", e)
        raise