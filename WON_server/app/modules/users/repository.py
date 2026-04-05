from sqlalchemy.orm import Session
from typing import List, Optional
from app.modules.users.model import Theme, UserInterest
from app.modules.auth.model import User
from app.utils.performance import measure_time, PerformanceTimer
from app.utils.logging_utils import log_request, log_success, log_error, log_warning
import logging

logger = logging.getLogger(__name__)


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """사용자 ID로 조회"""
        return self.db.query(User).filter(User.id == user_id).first()

    def has_user_interests(self, user_id: int) -> bool:
        """사용자가 관심 산업을 선택했는지 확인"""
        count = (
            self.db.query(UserInterest)
            .filter(UserInterest.user_id == user_id)
            .count()
        )
        return count > 0

    def get_all_themes(self) -> List[Theme]:
        """모든 테마 조회"""
        log_request("UserRepository", "get_all_themes")
        try:
            with measure_time("테마 DB 쿼리", threshold_seconds=1.0):
                themes = self.db.query(Theme).all()
            log_success("UserRepository", "테마 조회", result_count=len(themes))
            return themes
        except Exception as e:
            log_error("UserRepository", "테마 조회", e)
            raise

    def get_user_interests(self, user_id: int) -> List[UserInterest]:
        """사용자의 관심 산업 조회"""
        log_request("UserRepository", "get_user_interests", user_id=user_id)
        try:
            with measure_time("관심 산업 DB 쿼리", threshold_seconds=1.0):
                interests = (
                    self.db.query(UserInterest)
                    .filter(UserInterest.user_id == user_id)
                    .all()
                )
            log_success("UserRepository", "관심 산업 조회", result_count=len(interests))
            return interests
        except Exception as e:
            log_error("UserRepository", "관심 산업 조회", e)
            raise

    def create_user_interests(
        self, user_id: int, theme_ids: List[int]
    ) -> List[UserInterest]:
        """사용자 관심 산업 저장"""
        log_request("UserRepository", "create_user_interests", user_id=user_id, theme_count=len(theme_ids))
        timer = PerformanceTimer("관심 산업 저장")
        
        try:
            # 기존 관심 산업 삭제
            timer.start("기존 데이터 삭제")
            self.db.query(UserInterest).filter(
                UserInterest.user_id == user_id
            ).delete()
            timer.end("기존 데이터 삭제")

            # 새로운 관심 산업 추가 (bulk insert 최적화)
            timer.start("새 데이터 추가")
            interests = []
            for theme_id in theme_ids:
                interest = UserInterest(
                    user_id=user_id,
                    theme_keyword=theme_id,
                )
                self.db.add(interest)
                interests.append(interest)
            timer.end("새 데이터 추가")

            # 커밋
            timer.start("DB 커밋")
            self.db.commit()
            timer.end("DB 커밋")
            
            timer.log_summary(threshold_seconds=1.0)
            log_success("UserRepository", "관심 산업 저장", result_count=len(interests))
            return interests
        except Exception as e:
            timer.log_summary()
            log_error("UserRepository", "관심 산업 저장", e)
            raise

    def delete_user_interests(self, user_id: int) -> bool:
        """사용자 관심 산업 삭제"""
        result = (
            self.db.query(UserInterest)
            .filter(UserInterest.user_id == user_id)
            .delete()
        )
        self.db.commit()
        return result > 0
