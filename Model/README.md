# 🤖 WonJourney AI Hub (원저니 AI 허브)

**WonJourney**의 지능형 엔진을 담당하는 서비스입니다.  
최신 LLM 기술과 RAG(검색 증강 생성) 파이프라인을 활용하여 실시간 금융 데이터 검색, 투자 제안 및 뉴스 요약 서비스를 제공합니다.

## 🛠️ 기술 스택

- **AI Framework**: LangChain, LangGraph
- **LLM Engine**: Google Gemini, AWS Bedrock (Claude 등)
- **RAG Pipeline**: Vector DB 기반 검색 증강 생성
- **Summarization**: KoBART (커스텀 요약 모델)
- **Language**: Python 3.10+
- **Framework**: FastAPI (API 서빙용)
- **Agent**: Tavily (실시간 웹 검색 엔진 연동)

## ✨ 주요 기능

- **금융 도메인 RAG**: 방대한 재무제표 및 기업 데이터를 학습 없이도 실시간으로 검색하여 정확한 답변 생성.
- **실시간 뉴스 분석**: 금융 뉴스를 스크래핑하여 핵심 내용을 요약하고 자산 영향도를 분석.
- **AI 자산 관리 에이전트**: 사용자 포트폴리오 정보를 바탕으로 맞춤형 투자 인사이트와 리밸런싱 제안.
- **MCP 연동**: 표준화된 도구 인터페이스를 통해 다양한 모델과 외부 데이터를 연결.

## 🚀 시작하기

### 로컬 실행 (Docker 사용 권장)

```bash
# Model 폴더로 이동
cd Model

# 1. .env 생성 (API Key 설정 필수: GOOGLE_API_KEY, AWS_ACCESS_KEY 등)
cp .env.example .env

# 2. Docker Compose 실행
docker compose up --build
```
→ **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

### 로컬 Python 환경 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 서버 실행
python app.py
```

## 📁 주요 폴더 구조

```
Model/
├── src/
│   ├── agents/          # LangGraph 기반 자율형 에이전트 로직
│   ├── chains/          # LangChain 워크플로우 정의
│   ├── fs_rag/          # 재무제표(Financial Statements) RAG 파이프라인
│   ├── news_summary/    # 뉴스 요약 및 분석 모듈
│   └── utils/           # 프롬프트 관리 및 공통 함수
├── data/                # 인덱싱을 위한 문서 및 벡터 DB 로컬 저장소
├── app.py               # FastAPI 서버 엔트리 포인트
├── build_index.py       # 벡터 DB 인덱스 생성 및 업데이트 스크립트
└── requirements.txt     # AI/LLM 관련 의존성 목록
```

## 📜 협업 가이드
- 프롬프트 수정 시 `src/utils/prompts.py` (또는 관련 파일)를 통해 버전 관리 및 통합을 권장합니다.
- 대규모 데이터 인덱싱 시 `build_index.py`를 활용하세요.
