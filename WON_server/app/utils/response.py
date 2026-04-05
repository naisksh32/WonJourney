'''
에러 응답을 실제 HTTPException 형태로 만들어주는 헬퍼
서비스·라우터에서 raise_app_error("AUTH-401") 호출할 때 실행
'''

from fastapi import HTTPException

ERROR_TABLE = {
    "AUTH-401": {
        "http": 401,
        "code": "AUTH-401",
        "message": "session_invalid",
        "description": "유효하지 않은 세션입니다",
    },
    "PF-404": {
        "http": 404,
        "code": "PF-404",
        "message": "portfolio_not_found",
        "description": "포트폴리오를 찾을 수 없습니다",
    },
    "PF-500": {
        "http": 500,
        "code": "PF-500",
        "message": "dashboard_build_failed",
        "description": "집계 실패",
    },
    "PF-501": {
        "http": 500,
        "code": "PF-501",
        "message": "internal_error",
        "description": "서버 내부 오류",
    },
}

def raise_app_error(code: str, description: str | None = None):
    if code not in ERROR_TABLE:
        raise HTTPException(status_code=500, detail="UNKNOWN ERROR")

    base = ERROR_TABLE[code]
    http = base["http"]

    detail = {
        "status": "error",
        "error": {
            "http": http,
            "code": base["code"],
            "message": base["message"],
            "description": description or base["description"],
        },
    }

    raise HTTPException(status_code=http, detail=detail)


def success(data):
    return {
        "status": "success",
        "data": data,
    }
