import os
from dotenv import load_dotenv

# .env 파일에서 환경 변수를 로드합니다.
# 이 스크립트는 프로젝트 루트가 아닌 'hitmap' 폴더에서 실행될 수 있으므로,
# .env 파일의 경로를 명시적으로 지정해주는 것이 더 안정적입니다.
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env')
load_dotenv(dotenv_path=dotenv_path)

# KIS API 관련 설정
APP_KEY = os.getenv("KIS_APP_KEY")
APP_SECRET = os.getenv("KIS_APP_SECRET")
BASE_URL = os.getenv("KIS_BASE_URL")
ACCESS_TOKEN = os.getenv("KIS_ACCESS_TOKEN")
