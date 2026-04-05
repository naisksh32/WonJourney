# 🌊 WonJourney Airflow (원저니 에어플로우)

**WonJourney**의 데이터 수집, 가공 및 자동화 배치 작업을 관리하는 데이터 파이프라인 서비스입니다.  
Apache Airflow를 사용하여 실시간 금융 뉴스 스크래핑 및 AI 모델 인덱싱 작업을 오케스트레이션합니다.

## 🛠️ 기술 스택

- **Framework**: Apache Airflow (v2.x)
- **Database**: MySQL (Providers 연동)
- **Scraping**: BeautifulSoup, lxml, feedparser
- **Container**: Docker, Docker Compose

## ✨ 주요 기능

- **뉴스 수집 파이프라인 (DAG)**: 매 정해진 시간마다 국내외 금융 뉴스 데이터를 수집하여 DB에 적재.
- **시장 데이터 업데이트**: 주식 및 시장 지표 데이터를 자동으로 갱신하는 워크플로우 운영.
- **AI 인덱싱 자동화**: 수집된 새로운 데이터를 `Model` 서버에 전달하여 RAG 인덱스를 주기적으로 업데이트.
- **모니터링**: 데이터 수집 과정의 성공 여부를 추적하고 장애 발생 시 알림 제공.

## 🚀 시작하기

### 로컬 실행 (Docker 권장)

```bash
# Airflow 폴더로 이동
cd Airflow

# 1. 초기화 및 실행
docker compose up --build
```
→ **Web UI**: [http://localhost:8080](http://localhost:8080) (Default ID: `airflow` / PW: `airflow`)

### 로컬 환경 설정
- `dags/` 폴더에 위치한 Python 파일을 통해 워크플로우가 정의됩니다.
- `requirements.txt`에 정의된 라이브러리를 통해 Airflow Worker가 작동합니다.

## 📁 주요 폴더 구조

```
Airflow/
├── dags/                # Airflow Directed Acyclic Graphs (파이프라인 정의)
│   ├── news_dag.py      # 뉴스 수집 자동화
│   └── update_index.py  # RAG 인덱스 업데이트
├── plugins/             # 커스텀 연산자(Operator) 및 훅(Hook)
├── config/              # Airflow 설정 파일
├── docker-compose.yaml  # Airflow 서비스 (Web, Scheduler, Worker 등) 설정
└── requirements.txt     # 데이터 수집 및 Airflow 추가 의존성
```

## 📜 협업 가이드
- 새로운 파이프라인 추가 시 `dags/` 폴더 내에 규칙에 맞는 Python 파일을 작성하세요.
- 데이터베이스 커넥션 설정은 Airflow Web UI의 `Admin > Connections`에서 관리합니다.
