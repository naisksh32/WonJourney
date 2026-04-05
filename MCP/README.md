# 🛠️ WonJourney MCP Server (원저니 MCP 서버)

**WonJourney**의 표준화된 도구(Tool) 인터페이스를 제공하는 MCP (Model Context Protocol) 서버입니다.  
AI 모델이 재무 데이터 및 포트폴리오 분석 도구에 안전하고 효율적으로 접근할 수 있도록 표준화된 통신 규약을 제공합니다.

## 🛠️ 기술 스택

- **Protocol**: Model Context Protocol (MCP)
- **Framework**: FastMCP (FastAPI 기반)
- **Language**: Python 3.10+
- **Integrations**: Model Server (RAG Pipeline 연동)

## ✨ 주요 기능

### 1. 재무 RAG 도구 ✅
- **기능**: 기업의 재무 데이터를 AI가 이해하기 쉬운 형태로 검색 및 반환.
- **도구명**: `search_financial_data`
- **사용 사례**: "삼성전자 2024년 영업이익 요약해줘" 등 질문 대응.

### 2. 기업 목록 조회 ✅
- **기능**: 서비스 내에서 분석 가능한 기업 목록을 실시간으로 확인.
- **도구명**: `get_company_list`

### 3. 포트폴리오 분석 도구 (구현 예정) ⏳
- **기능**: 백테스팅 및 리밸런싱 알고리즘을 AI 모델이 직접 호출하여 결과 생성.
- **도구명**: `analyze_portfolio`

## 🚀 시작하기

### 로컬 실행 (HTTP/SSE 모드)

```bash
# MCP 폴더로 이동
cd MCP

# 의존성 설치
pip install -r requirements.txt

# 서버 실행
python app.py
```

### Claude Desktop 등 MCP 클라이언트 연동 (stdio 모드)
환경 변수 `MCP_MODE=stdio`를 설정하여 터미널 표준 입출력을 통한 연동이 가능합니다.

## 📁 폴더 구조

```
MCP/
├── tools/               # MCP 도구 모듈 (Tool definitions)
│   ├── financial.py     # 재무 RAG 관련 도구 (Model 서버 연동)
│   └── portfolio.py     # 포트폴리오 분석 관련 도구
├── app.py               # MCP 서버 메인 로직 및 엔드포인트
├── Dockerfile           # MCP 서버 배포를 위한 설정
└── requirements.txt     # MCP 관련 라이브러리 목록
```

## 📜 협업 가이드
- 새로운 도구 추가 시 `tools/` 내에 모듈화하여 관리하는 것을 권장합니다.
- `app.py`에서 `FastMCP` 인스턴스에 도구를 등록하여 서비스에 즉시 반영하세요.
