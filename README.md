# 💰 WonJourney (원저니) - AI 기반 개인 맞춤형 자산 관리 서비스

![WonJourney Logo](https://raw.githubusercontent.com/FISA-conclave/FISA_Conclave/main/Frontend/public/logo.png) <!-- 임시 경로, 로고가 있다면 수정 필요 -->

**WonJourney**는 우리금융그룹의 자산 관리 철학을 담아, AI 기술을 통해 개인의 자산을 더 쉽고 스마트하게 관리할 수 있도록 돕는 차세대 자산 관리 서비스입니다.

## 🌟 프로젝트 개요

- **프로젝트 명**: WonJourney (원저니)
- **팀명**: FISA Conclave (우리 피사 결집)
- **목표**: 복잡한 금융 데이터를 한눈에 파악하고, 개인화된 포트폴리오 분석과 AI 금융 전문가의 조언을 제공하여 사용자에게 최적의 투자 여정(Journey)을 제시합니다.

## 🏗️ 서비스 아키텍처 및 구성 요소

프로젝트는 총 5개의 주요 마이크로서비스로 구성되어 있으며, 각 서비스는 Docker 컨테이너 기반으로 독립적이고 유기적으로 작동합니다.

### 1. 🖥️ [Frontend](./Frontend)
- **역할**: 사용자 인터페이스(UI/UX) 및 대시보드 제공
- **기술 스택**: React, Vite, Tailwind CSS, Ant Design, Recharts, Framer Motion
- **주요 기능**: 자산 현황 시각화, AI 챗봇 인터페이스, 투자 포트폴리오 추천 화면

### 2. ⚙️ [WON_server (Core Backend)](./WON_server)
- **역할**: 서비스 비즈니스 로직 처리 및 데이터 관리
- **기술 스택**: FastAPI, SQLAlchemy, MySQL, Redis, Pandas
- **주요 기능**: 회원 관리, 포트폴리오 로직, 금융 지표 계산, API Gateway

### 3. 🤖 [Model (AI Hub)](./Model)
- **역할**: AI 엔진 및 RAG(검색 증강 생성) 파이프라인 운영
- **기술 스택**: LangChain, Google Gemini, AWS Bedrock, KoBART
- **주요 기능**: 금융 도메인 RAG, 뉴스 요약, 투자 추천 모델, 대화형 AI 백엔드

### 4. 🌊 [Airflow (Data Pipeline)](./Airflow)
- **역할**: 데이터 수집, 가공 및 자동화 배치 작업 관리
- **기술 스택**: Apache Airflow, BeautifulSoup, lxml, MySQL
- **주요 기능**: 실시간 금융 뉴스 스크래핑, 시장 데이터 자동 수집, AI 인덱싱 자동화 파이프라인

### 5. 🛠️ [MCP (Model Context Protocol)](./MCP)
- **역할**: 표준화된 도구(Tool) 인터페이스를 통한 데이터 연동
- **기술 스택**: FastAPI (MCP), Python
- **주요 기능**: LLM을 위한 표준 재무 데이터 조회 도구, 포트폴리오 분석 툴킷 제공

## 🚀 시작하기

전체 서비스를 로컬에서 실행하기 위해서는 각 폴더의 `docker-compose.yml` 설정을 확인하세요. (전체 통합 실행 스크립트가 있다면 여기에 추가)

```bash
# 전체 프로젝트 클론
git clone https://github.com/FISA-conclave/FISA_Conclave.git
cd FISA_Conclave
```

## 🤝 협업 컨벤션

- **Git Flow**: `main` <- `dev` <- `feat/...`
- **Commit Message**: [Gitmoji](https://gitmoji.dev/)를 사용한 시맨틱 커밋 메시지 권장
- **Coding Standard**: 각 서비스 폴더 내 `CONVENTION.md` 참조
