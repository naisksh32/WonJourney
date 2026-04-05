from sqlalchemy.orm import Session
from typing import List
import logging
from app.modules.users.repository import UserRepository
from app.modules.users.model import Theme, UserInterest
from app.utils.response import raise_app_error
from app.utils.performance import measure_time
from app.utils.logging_utils import log_request, log_success, log_error

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def get_user_info(self, user_id: int) -> dict:
        """사용자 정보 및 관심 산업 선택 여부 조회"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            raise_app_error("USER-404", description="사용자를 찾을 수 없습니다.")

        has_interests = self.repo.has_user_interests(user_id)

        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "has_interests": has_interests,
        }

    def get_all_themes(self) -> List[dict]:
        """모든 테마 조회"""
        log_request("UserService", "get_all_themes")
        with measure_time("테마 조회", threshold_seconds=0.5):
            themes = self.repo.get_all_themes()
        result = [{"id": theme.id, "keyword": theme.keyword} for theme in themes]
        log_success("UserService", "테마 조회", result_count=len(result))
        return result

    def get_user_interests(self, user_id: int) -> List[dict]:
        """사용자의 관심 산업 조회"""
        log_request("UserService", "get_user_interests", user_id=user_id)
        with measure_time("관심 산업 조회", threshold_seconds=0.5):
            interests = self.repo.get_user_interests(user_id)
        result = [
            {
                "id": interest.id,
                "user_id": interest.user_id,
                "theme_keyword": interest.theme_keyword,
                "created_at": interest.created_at.isoformat() if interest.created_at else None,
            }
            for interest in interests
        ]
        log_success("UserService", "관심 산업 조회", result_count=len(result))
        return result

    def save_user_interests(self, user_id: int, theme_ids: List[int]) -> List[dict]:
        """사용자 관심 산업 저장"""
        log_request("UserService", "save_user_interests", user_id=user_id, theme_count=len(theme_ids))
        
        try:
            with measure_time("관심 산업 저장", threshold_seconds=1.0):
                # 사용자 존재 확인
                user = self.repo.get_user_by_id(user_id)
                if not user:
                    raise_app_error("USER-404", description="사용자를 찾을 수 없습니다.")

                # 테마 ID 유효성 검증 (themes 테이블에서 직접 확인)
                if theme_ids:
                    # themes 테이블에서 존재하는 ID만 확인
                    existing_theme_ids = set(
                        self.repo.db.query(Theme.id)
                        .filter(Theme.id.in_(theme_ids))
                        .all()
                    )
                    existing_theme_ids = {t[0] for t in existing_theme_ids}
                    invalid_ids = set(theme_ids) - existing_theme_ids
                    
                    if invalid_ids:
                        raise_app_error(
                            "USER-400",
                            description=f"유효하지 않은 테마 ID: {invalid_ids}",
                        )

                # 관심 산업 저장
                interests = self.repo.create_user_interests(user_id, theme_ids)

            # UserInterestResponse 형태로 반환 (캐시 업데이트용)
            result = [
                {
                    "id": interest.id,
                    "user_id": interest.user_id,
                    "theme_keyword": interest.theme_keyword,
                    "created_at": interest.created_at.isoformat() if interest.created_at else None,
                }
                for interest in interests
            ]
            log_success("UserService", "관심 산업 저장", result_count=len(result))
            return result
        except Exception as e:
            log_error("UserService", "관심 산업 저장", e)
            raise
