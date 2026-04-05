# 공통 에러 코드 테이블 (레지스트리)
# 필요 시 i18n, 로그 레벨, 재시도 정책 등을 확장 가능

ERRORS = {
    # 인증/세션
    "AUTH-401": {
        "http_status": 401,
        "message": "session_invalid",
        "description": "세션 검증 실패"
    },

    # 포트폴리오
    "PF-404": {
        "http_status": 404,
        "message": "portfolio_not_found",
        "description": "포트폴리오 없음/접근 불가"
    },
    "PF-500": {
        "http_status": 500,
        "message": "dashboard_build_failed",
        "description": "집계 실패(Redis/RDB/LLM/시세)"
    },
    "PF-501": {
        "http_status": 500,
        "message": "internal_error",
        "description": "기타 서버 내부 오류"
    },

    # 사용자
    "USER-400": {
        "http_status": 400,
        "message": "invalid_request",
        "description": "잘못된 요청"
    },
    "USER-404": {
        "http_status": 404,
        "message": "user_not_found",
        "description": "사용자를 찾을 수 없음"
    },
}
