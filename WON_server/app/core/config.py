# backend/app/core/config.py
from pydantic import Field
# BaseSettings와 V2 설정을 위한 SettingsConfigDict를 pydantic_settings에서 임포트
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal
import os
from pathlib import Path

# .env 파일 자동 로드
from dotenv import load_dotenv

# 프로젝트 루트 기준으로 .env 찾기
# (Docker 환경에서 .env 로딩 경로가 문제가 될 수 있으나,
# pydantic-settings의 env_file 설정을 주로 사용하여 해결하므로 일단 유지)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
env_path = BASE_DIR / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    # Pydantic V2 설정: class Config를 대체합니다.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        # 'Extra inputs are not permitted' 오류를 해결하기 위해
        # 정의되지 않은 환경 변수를 무시하도록 'ignore' 설정 추가
        extra='ignore' 
    )

    # === App ===
    app_name: str = "WON Journey Backend"
    version: str = "1.0.0"
    # Field의 default와 env를 사용하여 환경 변수를 읽습니다.
    environment: Literal["development", "staging", "production"] = Field(
        default="development", validation_alias="APP_ENV"
    )

    # === Database ===
    # Field의 첫 번째 인자로 기본값을 설정하지 않으면 필수 필드가 됩니다.
    database_url: str = Field(..., validation_alias="DATABASE_URL")

    # === Redis ===
    redis_host: str = Field(default="localhost", validation_alias="REDIS_HOST")
    redis_port: int = Field(default=6379, validation_alias="REDIS_PORT")
    
    @property
    def redis_url(self) -> str:
        """Redis URL 자동 생성"""
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    # === OAuth ===
    google_client_id: str | None = Field(default=None, validation_alias="GOOGLE_CLIENT_ID")
    google_client_secret: str | None = Field(default=None, validation_alias="GOOGLE_CLIENT_SECRET")
    kakao_rest_api_key: str | None = Field(default=None, validation_alias="KAKAO_REST_API_KEY")
    kakao_redirect_uri: str = Field(
        default="http://localhost:3000/auth/kakao/callback", 
        validation_alias="KAKAO_REDIRECT_URI"
    )
    
    # === Session / Mock ===
    use_mock_session: bool = Field(default=False, validation_alias="USE_MOCK_SESSION")

    # === KIS API ===
    kis_app_key: str | None = Field(default=None, validation_alias="KIS_APP_KEY")
    kis_app_secret: str | None = Field(default=None, validation_alias="KIS_APP_SECRET")
    kis_cano: str | None = Field(default=None, validation_alias="KIS_CANO")
    kis_acct_gubn: str | None = Field(default=None, validation_alias="KIS_ACCT_GUBN")
    kis_base_url: str | None = Field(default=None, validation_alias="KIS_BASE_URL")
    kis_access_token: str | None = Field(default=None, validation_alias="KIS_ACCESS_TOKEN")
    kis_approval_key: str | None = Field(default=None, validation_alias="KIS_APPROVAL_KEY")

    # === DART API ===
    dart_api_key: str | None = Field(default=None, validation_alias="DART_API_KEY")

    # === Sentiment Analysis Model ===
    # 허깅페이스 모델 이름 (3클래스: 긍정/부정/중립)
    # FISA-conclave/klue-roberta-news-sentiment: 0(negative/악재), 1(neutral/중립), 2(positive/호재)
    sentiment_model_name: str = Field(
        default="FISA-conclave/klue-roberta-news-sentiment",
        validation_alias="SENTIMENT_MODEL_NAME"
    )

    # === Weather API ===
    weather_api_key: str | None = Field(default=None, validation_alias="WEATHER_API_KEY")


# 싱글톤 인스턴스
settings = Settings()