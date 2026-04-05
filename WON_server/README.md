# ⚙️ WonJourney Backend (원저니 백엔드)

**WonJourney**의 핵심 비즈니스 로직과 데이터 처리를 담당하는 백엔드 서버입니다.  
FastAPI 프레임워크를 기반으로 고성능 API 서비스를 제공하며, 금융 데이터와 사용자 포트폴리오를 관리합니다.

## 🛠️ 기술 스택

- **Framework**: FastAPI
- **Language**: Python 3.10+
- **Database**: MySQL (MariaDB 호환), Redis (캐싱/세션 관리)
- **ORM**: SQLAlchemy (v2.0)
- **Validation**: Pydantic (v2.7)
- **Scheduling**: APScheduler (자동화 작업)
- **Testing**: PyTest
- **Container**: Docker, Docker Compose

## ✨ 주요 기능

- **회원 관리 및 인증**: JWT 기반의 안전한 회원 인증 및 권한 관리 시스템.
- **포트폴리오 분석**: 사용자 자산 상태를 기반으로 한 금융 지표 계산 및 로직 처리.
- **금융 데이터 연동**: 시장 지표 및 자산 가격 데이터 관리 (MySQL/Redis 연동).
- **API 서버**: Frontend와의 통신을 위한 RESTful API 및 Swagger 문서 제공.

## 🚀 시작하기

### 로컬 실행 (Docker 사용 권장)

```bash
# WON_server 폴더로 이동
cd WON_server

# 1. .env 생성 (필수 환경 변수 설정)
cp .env.example .env

# 2. Docker Compose 실행
docker compose up --build
```
→ **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

### 로컬 Python 환경 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 서버 실행 (uvicorn)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 📁 주요 폴더 구조

```
WON_server/
├── app/
│   ├── api/             # API 엔드포인트 정의 (v1)
│   ├── core/            # 보안, 설정, 공통 유틸리티
│   ├── crud/            # DB CRUD 로직 (SQLAlchemy)
│   ├── models/          # DB 스키마 정의
│   ├── schemas/         # Pydantic 데이터 검증 모델
│   └── services/        # 복잡한 비즈니스 로직 및 서비스 레이어
├── scripts/             # 초기 데이터 세팅 및 스크립트
├── tests/               # 단위 및 통합 테스트
├── docker-compose.yml   # Docker 설정
└── requirements.txt     # Python 의존성 목록
```

## 📜 협업 가이드
- 모든 API 명세는 `/docs`에서 확인할 수 있습니다.
- DB 마이그레이션 및 커밋 규칙은 `CONVENTION.md`를 필독하세요.
