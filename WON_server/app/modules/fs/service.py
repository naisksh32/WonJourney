import os
import json
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any
import logging

from app.db.database import get_db
from .repository import FSRepository 
from app.utils.performance import measure_time
from app.utils.logging_utils import log_request, log_success, log_error, log_warning

# ⭐️ [추가] DB 모델 임포트 (최신 정보를 가져오기 위함)
from app.modules.market.model import AssetInfo
from app.modules.users.model import StockTheme

logger = logging.getLogger(__name__)

# 전처리 데이터 경로 설정
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROCESSED_DATA_DIR = os.path.join(CURRENT_DIR, "processed_data")

class FSService:
    """
    FS 서비스:
    - 상세 조회: DB에서 기본 정보(이름, 업종) 조회 + 로컬 JSON 파일(차트 데이터) 로드
    - 검색: DB AssetInfo 테이블 사용
    """
    def __init__(self, db: Session = Depends(get_db)):
        self.repo = FSRepository(db)

    def get_financial_data_for_visualization(self, dart_no: str) -> Dict[str, Any]:
        """
        [하이브리드 방식]
        1. DB에서 최신 기업 정보(이름, 코드, 업종)를 가져옵니다.
        2. 업종을 확인하여 금융업이면 차트 데이터 없이 바로 반환합니다.
        3. 로컬 JSON 파일(차트 데이터)을 읽어서 반환합니다.
        """
        
        # --- 1. DB에서 최신 메타데이터 조회 ---
        asset_name = "Unknown Company"
        sector_code = "000000"
        sector = ""
        
        try:
            # DB에서 dart_no로 기업 찾기
            asset_info = self.repo.db.query(AssetInfo).filter(AssetInfo.dart_no == dart_no).first()
            
            if asset_info:
                asset_name = getattr(asset_info, 'asset_name', 'Unknown')
                asset_code = getattr(asset_info, 'asset_code', None)
                # sector_code가 없으면 asset_code 사용 (DB 구조에 맞게)
                sector_code = getattr(asset_info, 'sector_code', getattr(asset_info, 'asset_code', '000000'))
                # 업종 정보 가져오기 (stock_industry 또는 sector)
                sector = getattr(asset_info, 'sector', '') or ""
        except Exception as e:
            log_warning("FSService", "DB 조회 실패", dart_no=dart_no, error=str(e))
            # DB 에러가 나도 멈추지 않고 파일 읽기로 넘어감

        # --- 2. 금융업 필터링 (DB 정보 기준) ---
        # 이 키워드가 업종에 포함되면 차트 데이터를 로드하지 않고 바로 리턴
        finance_keywords = ['은행', '증권', '보험', '금융', '캐피탈', '카드', '리츠', '스팩']
        if sector and any(keyword in sector for keyword in finance_keywords):
            return {
                "name": asset_name,
                "code": asset_code or sector_code,
                "dart_no": dart_no,
                "industry": sector,
                "asset_code": asset_code,
                "visualizations": None, # 시각화 데이터 없음
                "message": "금융업종은 현재 상세 분석 차트를 지원하지 않습니다."
            }

        # --- 3. 파일(캐시) 읽기 ---
        file_path = os.path.join(PROCESSED_DATA_DIR, f"{dart_no}.json")

        # 파일이 없는 경우 처리
        if not os.path.exists(file_path):
            # 파일은 없지만 DB에 기업 정보가 있다면? -> '데이터 없음' 상태로 기본 정보만 반환
            # (프론트엔드가 404 에러 화면 대신 '준비 중' 화면을 띄울 수 있게 함)
            if asset_name != "Unknown Company":
                return {
                    "name": asset_name,
                    "code": asset_code or sector_code,
                    "dart_no": dart_no,
                    "industry": sector,
                    "asset_code": asset_code,
                    "visualizations": None,
                    "message": "데이터 파일이 존재하지 않습니다."
                }
            
            # DB에도 없고 파일도 없으면 진짜 404
            raise HTTPException(
                status_code=404, 
                detail=f"금융업은 일반 기업과 재무제표 회계 기준이 달라 현재 상세 분석 차트를 제공하지 않고 있습니다. (DART: {dart_no})"
            )

        # 파일 읽기 및 병합
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 저장된 데이터에 에러 메시지가 있는지 확인
            if 'error' in data:
                 return {
                     "name": asset_name if asset_name != "Unknown Company" else data.get("name"),
                     "code": asset_code or (sector_code if sector_code != "000000" else data.get("code")),
                     "dart_no": dart_no,
                     "industry": sector,
                     "asset_code": asset_code,
                     "visualizations": None,
                     "message": data.get("message", "데이터 처리에 실패했습니다.")
                 }

            # ⭐️ [핵심] 파일에 있는 정보 대신, 방금 DB에서 가져온 최신 정보로 덮어쓰기
            # (파일에는 industry가 비어있을 수 있으므로 이 과정이 중요함)
            if asset_name != "Unknown Company":
                data['name'] = asset_name
                data['code'] = asset_code or sector_code
                data['industry'] = sector # DB의 최신 업종 정보 주입!
                if asset_code:
                    data['asset_code'] = asset_code
                 
            return data

        except json.JSONDecodeError:
            raise HTTPException(status_code=500, detail=f"JSON 파일 손상됨: {dart_no}")
        except Exception as e:
            log_error("FSService", "파일 읽기", e)
            raise HTTPException(status_code=500, detail="서버 내부 오류")

    def search_asset_autocomplete(self, term: str):
        """
        자동 완성 검색 (DB 사용)
        """
        if not term: return []
        try:
            # Repository의 검색 로직 사용
            assets = self.repo.search_assets(term)
            # 결과 매핑
            return [{"name": a.asset_name, "dart_no": a.dart_no, "code": a.asset_code} for a in assets]
        except Exception as e:
            log_error("FSService", "검색 기능", e)
            return []

    def get_company_themes(self, company_name: str, asset_code: str = None) -> list[Dict[str, Any]]:
        """
        기업명 또는 asset_code로 테마 조회 (stock_themes 테이블)
        
        Args:
            company_name: 기업명 (asset_name과 매칭)
            asset_code: 종목코드 (asset_code와 매칭, 우선 사용)
        
        Returns:
            키워드 목록 [{"keyword": str}, ...] (중복 제거, null 제외)
        """
        log_request("FSService", "get_company_themes", company_name=company_name, asset_code=asset_code)
        
        if not company_name and not asset_code:
            log_warning("FSService", "company_name과 asset_code가 모두 없음")
            return []
        
        try:
            with measure_time("테마 조회", threshold_seconds=1.0):
                # asset_code가 있으면 asset_code로 조회, 없으면 asset_name으로 조회
                if asset_code:
                    themes = (
                        self.repo.db.query(StockTheme)
                        .filter(StockTheme.asset_code == asset_code)
                        .all()
                    )
                else:
                    themes = (
                        self.repo.db.query(StockTheme)
                        .filter(StockTheme.asset_name == company_name)
                        .all()
                    )
                
                # keyword만 추출 (null 제외, 중복 제거)
                keywords = set()
                for theme in themes:
                    if theme.keyword:
                        keywords.add(theme.keyword)
            
            result = [{"keyword": keyword} for keyword in sorted(keywords)]
            log_success("FSService", "테마 조회", result_count=len(result))
            return result
        except Exception as e:
            log_error("FSService", "테마 조회", e)
            return []