
### `backend/CONVENTION.md`

# 개발 컨벤션 가이드 (Finance AI Backend)

> **목표**: 코드 일관성, 유지보수성, 협업 효율성 확보  

---

## 1. 코드 스타일 & 네이밍

| 항목 | 규칙 |
|------|------|
| **파이썬 스타일** | [PEP 8](https://peps.python.org/pep-0008/) 준수 |
| **파일명** | `snake_case.py` (예: `portfolio_service.py`) |
| **변수/함수/메서드** | `snake_case` |
| **클래스** | `PascalCase` |
| **상수** | `UPPER_SNAKE_CASE` |
| **API 경로** | `/api/v1/snake_case` |
| **JSON 필드** | `snake_case` |

```python
# Good
def get_user_portfolio(user_id: int) -> dict:
    ...

# Bad
def getUserPortfolio(UserID):
    ...

```


---

## 2. 아키텍처 & 파일 구조

```
backend/app/modules/{module}/
├── router.py      → FastAPI 라우터 (thin)
├── service.py     → 비즈니스 로직
├── repository.py  → DB 쿼리
├── schema.py      → Pydantic 모델
└── model.py       → SQLAlchemy 모델
```

- **라우터는 얇게**: 로직 없음, `service` 호출만
- **서비스는 DI 기반**: `Depends(get_db)`, `Depends(get_redis)`
- **리포지토리는 쿼리만**: 비즈니스 로직 금지

---

## 3. 응답 형식 (항상 `utils/response.py` 사용)

```json
{ "status": "success", "data": { ... } }
{ "status": "error",   "message": "...", "code": "ERROR_CODE" }
```

```python
from app.utils.response import success, error

return success(data)
raise HTTPException(400, detail=error("Invalid input", "INVALID_PARAM"))
```

---

## 4. 에러 코드 체계 (Error Code Convention)

| 코드 | 의미 | 사용 예 |
|------|------|--------|
| `AUTH_001` | 인증 실패 | 토큰 없음 |
| `AUTH_002` | 세션 만료 | `Session-Id` 만료 |
| `USER_001` | 사용자 없음 | `get_me()` 실패 |
| `PORTFOLIO_001` | 포트폴리오 없음 | `GET /portfolios/{id}` |
| `VALIDATION_001` | 입력 검증 실패 | 잘못된 JSON |
| `DB_001` | DB 쿼리 실패 | `SQLAlchemyError` |
| `CACHE_001` | Redis 연결 실패 | `get_redis()` 실패 |

> **규칙**: `{MODULE}_{NNN}` 형식, 3자리 숫자, 영문 대문자

---

## 5. 로깅 레벨 가이드

| 레벨 | 사용 시점 | 예시 |
|------|----------|------|
| `DEBUG` | 개발 중 디버깅 | `logger.debug("User ID: %s", user_id)` |
| `INFO` | 정상 동작 기록 | `logger.info("Portfolio created: %s", pf_id)` |
| `WARNING` | 비정상적이지만 복구 가능 | `logger.warning("Cache miss for news")` |
| `ERROR` | 예외 발생, 사용자 영향 | `logger.error("DB error", exc_info=e)` |
| `CRITICAL` | 시스템 다운 위험 | `logger.critical("Redis down")` |

```python
from app.core.logger import logger

logger.info("Study progress updated", extra={"user_id": 123, "lesson_id": 5})
```

---

## 6. 의존성 주입 (DI)

```python
from fastapi import Depends
from app.db.database import get_db
from app.db.redis_client import get_redis
from app.utils.session import get_session_id

@router.get("/")
async def read_root(
    db = Depends(get_db),
    redis = Depends(get_redis),
    session_id = Depends(get_session_id)
):
    ...
```

---

## 7. 데이터 저장 전략

| 데이터 | 저장소 | TTL | 동기화 |
|--------|--------|-----|--------|
| 사용자, 포트폴리오, 학습 진도 | **MySQL** | 영구 | 주 저장소 |
| 뉴스 피드, 히트맵 | **Redis** | -- | Airflow DAG 갱신 |
| 학습 진도 스냅샷 | **Redis** | -- | DB 변경 → Redis 동기화 |
| 백테스팅 결과 | **Redis** | -- | 계산 후 저장 |

---

## 8. 커밋 메시지 규칙 (Gitmoji + Issue 기반)

> **형식**:  
>
> `[#Issue_num] <gitmoji> <type>(<모듈>): <간략 설명>`
>
> ex : `[#1] ✨feat : 진도 저장 API 구현`

| 요소 | 설명 | 예시 |
|------|------|------|
| `#Issue_num` | GitHub 이슈 번호 (생략 가능) | `#123` |
| `<gitmoji>` | [Gitmoji](https://gitmoji.dev) 사용 | New Feature, Bug Fix, Refactor, Documentation, Test, Chore |
| `<type>` | Conventional Commits | `feat`, `fix`, `refactor`, `docs`, `test`, `chore` |
| `(<모듈>)` | 변경된 모듈명 | `study`, `portfolio`, `auth` |
| `<간략 설명>` | 50자 이내, 동사로 시작 | `진도 저장 API 구현` |

---
### convention
| gitmoji | 단위 | 설명 |
| --- | --- | --- |
| ✨ (:new:)| Feat | 새로운 기능 추가 |
| 🐛 (:bug:) | Fix | 버그/기능에 따른 코드 변경 시 |
| ♻️ (:recycle:)| Refactor | 코드의 가독성, 효율성을 위한 코드 변경 시 (기능의 문제 X) |
| 📝 (:memo:) | Docs | 문서 추가/수정/삭제 |
| 🔧 (:wrench:) | Chore | 설정 추가/변경 |
| ✅ (:test:)| Test | 테스트 코드 추가/수정 |

### 예시 커밋 메시지

```text
[#123] ✨FEAT(study): 진도 저장 API 구현
[#124] 🐛FIX(portfolio): soft-delete 누락 수정
[#125] ♻️REFACTOR(market): 캐시 로직 정리
[#126] 📝DOCS: CONVENTION.md 업데이트
[#127] ✅TEST(study): repository 유닛 테스트 추가
[#128] 🔧CHORE: 의존성 버전 고정
```
---


## 9. 테스트 & 문서화

- **테스트 위치**: `backend/tests/`
- **파일명**: `test_{module}.py`
- **프레임워크**: `pytest`
- **Swagger**: 모든 엔드포인트 `/docs`에서 확인

```bash
docker compose exec api pytest
```

---

## 10. Docker 개발 워크플로우

```bash
# 개발 시작
docker compose up --build

# 로그 확인
docker compose logs -f api

# DB 접속
docker compose exec db mysql -uroot -ppassword portfolio_service
```

---

## TL;DR 요약

| 항목 | 규칙 |
|------|------|
| 네이밍 | `snake_case` |
| 응답 | `success()` / `error()` |
| 에러코드 | `{MODULE}_{NNN}` |
| 로깅 | `INFO` 정상, `ERROR` 예외 |
| 아키텍처 | `router → service → repo` |
| DB | MySQL(영속), Redis(캐시) |
| 커밋 | `feat: study ...` |

---


