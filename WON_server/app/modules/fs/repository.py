import json
import os
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.modules.market.model import AssetInfo 

class FSRepository:
    def __init__(self, db: Session):
        self.db = db

    def search_assets(self, term: str, limit: int = 20):
        """AssetInfo 단독 검색"""
        if not term: return []
        pattern = f"%{term}%"
        return self.db.query(AssetInfo.asset_name, AssetInfo.dart_no, AssetInfo.asset_code)\
            .filter(AssetInfo.asset_type == 'ST', AssetInfo.dart_no.isnot(None),
                    or_(AssetInfo.asset_name.like(pattern), AssetInfo.asset_code.like(pattern)))\
            .limit(limit).all()

    # ... (파일 로드 메서드들은 기존 그대로 유지) ...
    # _get_data_path, _load_json_file 등
    def _get_data_path(self, dart_no: str) -> str:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, "data", dart_no)

    def _load_json_file(self, file_path: str):
        try:
            with open(file_path, 'r', encoding='utf-8') as f: return json.load(f)
        except: return None

    def get_combined_financials(self, dart_no: str):
        # ... 기존 코드와 동일 ...
        path = self._get_data_path(dart_no)
        try:
            for f in os.listdir(path):
                if f.endswith("_financials_combined.json"):
                    return self._load_json_file(os.path.join(path, f))
        except: pass
        return None
    
    # get_all_dividend_files, get_all_major_indicator_files 도 기존 유지
    def get_all_dividend_files(self, dart_no: str):
        # ... 기존 코드 복사 ...
        path = os.path.join(self._get_data_path(dart_no), "dividends")
        res = []
        try:
            for f in os.listdir(path):
                if f.endswith(".json"):
                    d = self._load_json_file(os.path.join(path, f))
                    if d: 
                        if isinstance(d, list): res.extend(d)
                        else: res.append(d)
        except: pass
        return res

    def get_all_major_indicator_files(self, dart_no: str):
        # ... 기존 코드 복사 ...
        path = os.path.join(self._get_data_path(dart_no), "major_indicators")
        res = []
        try:
            for f in os.listdir(path):
                if f.endswith(".json"):
                    d = self._load_json_file(os.path.join(path, f))
                    if d: 
                        if isinstance(d, list): res.extend(d)
                        else: res.append(d)
        except: pass
        return res