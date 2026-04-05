"""
성능 측정 및 모니터링 유틸리티
"""
import time
import logging
from functools import wraps
from typing import Callable, Any
from contextlib import contextmanager

logger = logging.getLogger(__name__)


@contextmanager
def measure_time(operation_name: str, threshold_seconds: float = 1.0):
    """
    코드 블록의 실행 시간을 측정하는 컨텍스트 매니저
    
    Args:
        operation_name: 작업 이름 (로깅용)
        threshold_seconds: 경고를 표시할 임계값 (초)
    
    Example:
        with measure_time("데이터베이스 쿼리"):
            result = db.query(...)
    """
    start_time = time.time()
    try:
        yield
    finally:
        elapsed = time.time() - start_time
        if elapsed > threshold_seconds:
            logger.warning(f"⚠️ [{operation_name}] 실행 시간이 {threshold_seconds}초 초과: {elapsed:.3f}초")
        else:
            logger.debug(f"✅ [{operation_name}] 실행 완료: {elapsed:.3f}초")


def log_performance(operation_name: str = None, threshold_seconds: float = 1.0):
    """
    함수 실행 시간을 측정하는 데코레이터
    
    Args:
        operation_name: 작업 이름 (None이면 함수명 사용)
        threshold_seconds: 경고를 표시할 임계값 (초)
    
    Example:
        @log_performance("사용자 조회", threshold_seconds=0.5)
        def get_user(user_id: int):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            with measure_time(op_name, threshold_seconds):
                return func(*args, **kwargs)
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            with measure_time(op_name, threshold_seconds):
                return await func(*args, **kwargs)
        
        # 비동기 함수인지 확인
        if hasattr(func, '__code__') and 'async' in str(func.__code__.co_flags):
            return async_wrapper
        return sync_wrapper
    
    return decorator


class PerformanceTimer:
    """
    여러 단계의 성능을 측정하는 클래스
    
    Example:
        timer = PerformanceTimer("포트폴리오 조회")
        timer.start("DB 쿼리")
        data = db.query(...)
        timer.end("DB 쿼리")
        
        timer.start("데이터 변환")
        result = transform(data)
        timer.end("데이터 변환")
        
        timer.log_summary()  # 전체 요약 출력
    """
    
    def __init__(self, operation_name: str):
        self.operation_name = operation_name
        self.start_time = time.time()
        self.stages: dict[str, float] = {}
        self.current_stage: str = None
        self.current_stage_start: float = None
    
    def start(self, stage_name: str):
        """단계 시작"""
        if self.current_stage:
            self.end(self.current_stage)
        self.current_stage = stage_name
        self.current_stage_start = time.time()
    
    def end(self, stage_name: str = None):
        """단계 종료"""
        if stage_name is None:
            stage_name = self.current_stage
        
        if stage_name and self.current_stage_start:
            elapsed = time.time() - self.current_stage_start
            if stage_name not in self.stages:
                self.stages[stage_name] = 0
            self.stages[stage_name] += elapsed
            self.current_stage = None
            self.current_stage_start = None
    
    def log_summary(self, threshold_seconds: float = 1.0):
        """전체 요약 로그 출력"""
        total_elapsed = time.time() - self.start_time
        logger.info(f"✅ [{self.operation_name}] 전체 완료: {total_elapsed:.3f}초")
        
        if self.stages:
            for stage, elapsed in self.stages.items():
                if elapsed > threshold_seconds:
                    logger.warning(f"  ⚠️ {stage}: {elapsed:.3f}초")
                else:
                    logger.debug(f"  - {stage}: {elapsed:.3f}초")
        
        if total_elapsed > threshold_seconds * 2:
            logger.warning(f"⚠️ [{self.operation_name}] 전체 처리 시간이 {threshold_seconds * 2}초 초과: {total_elapsed:.3f}초")
