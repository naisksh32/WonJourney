# 🖥️ WonJourney Frontend (원저니 프론트엔드)

**WonJourney**의 사용자 인터페이스(UI/UX)를 담당하는 프론트엔드 저장소입니다.  
Vite와 React를 기반으로 제작되었으며, 사용자 친화적인 대시보드와 AI 챗봇 인터페이스를 제공합니다.

## 🛠️ 기술 스택

- **Framework**: React 18
- **Build Tool**: Vite
- **Language**: JavaScript / TypeScript
- **Styling**: Tailwind CSS, Ant Design (v6)
- **UI Components**: Radix UI, Lucide React, Framer Motion
- **Visualization**: Recharts, D3.js
- **Routing**: React Router v7
- **Networking**: Axios

## ✨ 주요 기능

- **자산 관리 대시보드**: 개인 포트폴리오 현황을 한눈에 볼 수 있는 시각화 차트 제공.
- **AI 챗봇 인터페이스**: 자연스러운 대화와 실시간 금융 데이터 조회를 지원하는 챗봇 화면.
- **금융 뉴스 피드**: 요약된 금융 뉴스를 실시간으로 확인할 수 있는 인터페이스.
- **포트폴리오 분석**: 자신의 투자 성향과 현재 자산 상태를 기반으로 한 AI 추천 리포트.

## 🚀 시작하기

### 설치 및 로컬 실행

```bash
# Frontend 폴더로 이동
cd Frontend

# 의존성 설치
npm install

# 개발 서버 실행
npm run dev
```

### Docker 실행

```bash
# 개발용 Docker 컨테이너 실행
docker compose -f Dockerfile.dev up
```

## 📁 주요 폴더 구조

```
Frontend/
├── public/              # 정적 자산 (이미지, 로고 등)
├── src/
│   ├── components/      # 공통 및 UI 컴포넌트 (Radix, AntD 커스텀)
│   ├── pages/           # 개별 페이지 (대시보드, 챗봇 등)
│   ├── hooks/           # 커스텀 React Hooks
│   ├── services/        # API 호출 및 서비스 로직 (Axios 등)
│   ├── utils/           # 유틸리티 함수
│   └── assets/          # 프로젝트 내부 스타일 및 리소스
├── tailwind.config.cjs  # Tailwind CSS 설정
└── vite.config.cjs      # Vite 설정
```

## 📜 협업 가이드
- 스타일 변경 시 `tailwind-presets`를 참고하여 일관성을 유지합니다.
- UI 컴포넌트 추가 시 `ANT_DESIGN_GUIDE.md`를 준수하세요.
