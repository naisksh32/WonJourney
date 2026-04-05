"""
로깅 유틸리티 함수
"""
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def log_request(module_name: str, operation: str, **kwargs):
    """
    요청 시작 로그를 일관된 형식으로 출력
    
    Args:
        module_name: 모듈 이름 (예: "UsersRouter", "NewsService")
        operation: 작업 설명 (예: "GET /interests", "get_user_interests")
        **kwargs: 추가 정보 (user_id, limit 등)
    """
    extra_info = ", ".join([f"{k}={v}" for k, v in kwargs.items() if v is not None])
    if extra_info:
        logger.info(f"[{module_name}] {operation} 요청 받음 - {extra_info}")
    else:
        logger.info(f"[{module_name}] {operation} 요청 받음")


def log_success(module_name: str, operation: str, result_count: Optional[int] = None, **kwargs):
    """
    성공 로그를 일관된 형식으로 출력
    
    Args:
        module_name: 모듈 이름
        operation: 작업 설명
        result_count: 결과 개수 (있는 경우)
        **kwargs: 추가 정보
    """
    extra_info = ", ".join([f"{k}={v}" for k, v in kwargs.items() if v is not None])
    if result_count is not None:
        logger.info(f"[{module_name}] ✅ {operation} 성공: {result_count}개" + (f" ({extra_info})" if extra_info else ""))
    else:
        logger.info(f"[{module_name}] ✅ {operation} 성공" + (f" ({extra_info})" if extra_info else ""))


def log_error(module_name: str, operation: str, error: Exception, include_traceback: bool = True):
    """
    에러 로그를 일관된 형식으로 출력
    
    Args:
        module_name: 모듈 이름
        operation: 작업 설명
        error: 발생한 예외
        include_traceback: 스택 트레이스 포함 여부
    """
    logger.error(f"[{module_name}] ❌ {operation} 실패: {type(error).__name__}: {str(error)}")
    if include_traceback:
        logger.exception(f"[{module_name}] 전체 스택 트레이스:")


def log_warning(module_name: str, message: str, **kwargs):
    """
    경고 로그를 일관된 형식으로 출력
    
    Args:
        module_name: 모듈 이름
        message: 경고 메시지
        **kwargs: 추가 정보
    """
    extra_info = ", ".join([f"{k}={v}" for k, v in kwargs.items() if v is not None])
    if extra_info:
        logger.warning(f"[{module_name}] ⚠️ {message} ({extra_info})")
    else:
        logger.warning(f"[{module_name}] ⚠️ {message}")


def log_cache_hit(module_name: str, cache_key: str, elapsed: float = None):
    """캐시 히트 로그"""
    if elapsed is not None:
        logger.info(f"[{module_name}] ✅ 캐시에서 응답 반환 (소요 시간: {elapsed:.3f}초)")
    else:
        logger.info(f"[{module_name}] ✅ 캐시에서 응답 반환")


def log_cache_miss(module_name: str, reason: str = "캐시 미스"):
    """캐시 미스 로그"""
    logger.info(f"[{module_name}] {reason}, DB에서 조회 시작")
