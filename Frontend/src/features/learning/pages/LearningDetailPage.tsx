// 레슨 상세 페이지 내용

// src/features/learning/pages/LearningDetailPage.tsx
import { useParams } from "react-router-dom";
import { MarkdownLesson } from "../components/MarkdownLesson";

// 레벨별 구조 정의
const LEVELS = [
  {
    level: 1,
    title: "Level 1. 기초 이해",
    lessons: ["1-0", "1-1", "1-2", "1-3", "1-4"],
  },
  {
    level: 2,
    title: "Level 2. 재무상태표",
    lessons: ["2-1", "2-2", "2-3", "2-4", "2-5"],
  },
  {
    level: 3,
    title: "Level 3. 손익계산서",
    lessons: ["3-1", "3-2", "3-3"],
  },
  {
    level: 4,
    title: "Level 4. 현금흐름표",
    lessons: ["4-1", "4-2", "4-3", "4-4", "4-5"],
  },
  {
    level: 5,
    title: "Level 5. 실전 분석",
    lessons: ["5-1", "5-2"],
  },
];

const LESSON_MAP = {
  // URL: /learning/1-0  → slug: learn_1-0.md

  // ------------------ LEVEL 1 ------------------ //
  "1-0": {
    slug: "learn_1-0",
    title: "Level 1-0. 재무제표를 공부하기 전에 알아야 할 ‘사업 구조’",
    description: "재무제표를 보기 전에 사업 구조와 매출의 근원을 이해합니다.",
  },

  "1-1": {
    slug: "learn_1-1",
    title:
      "Level 1-1. 재무제표의 3대 구성요소(재무상태표·손익계산서·현금흐름표)",
    description:
      "재무상태표·손익계산서·현금흐름표의 역할과 연결 관계를 이해합니다.",
  },

  "1-2": {
    slug: "learn_1-2",
    title: "Level 1-2. 회계의 기본 등식 이해",
    description:
      "‘자산 = 부채 + 자본’이라는 기본 등식을 통해 자산·부채·자본의 의미를 정리합니다.",
  },

  "1-3": {
    slug: "learn_1-3",
    title: "Level 1-3. 재무제표를 보는 순서와 기본 접근법",
    description:
      "재무제표를 읽는 순서와 각 표에서 무엇을 먼저 볼지에 대한 기본 관점을 정리합니다.",
  },

  "1-4": {
    slug: "learn_1-4",
    title: "BONUS. 회계 작성 시 반드시 알아야 할 핵심 원칙",
    description:
      "재무제표가 작성되는 회계 원칙을 이해하고 장부상 이익과 현금의 차이를 파악합니다.",
  },


  // ------------------ LEVEL 2 ------------------ //

  "2-1": {
    slug: "learn_2-1",
    title: "Level 2-1. 자산의 구성: 유동자산과 비유동자산",
    description: "유동자산과 비유동자산의 차이를 이해하고 기업의 자산 구조를 해석합니다.",
  },

  "2-2": {
    slug: "learn_2-2",
    title: "Level 2-2. 부채의 구성: 유동부채와 비유동부채",
    description: "부채의 만기 구조를 이해하고 유동부채·비유동부채의 의미를 파악합니다.",
  },

  "2-3": {
    slug: "learn_2-3",
    title: "Level 2-3. 자본 항목의 구성",
    description: "자본의 구성요소와 기업의 자립도를 보여주는 자본 구조를 이해합니다.",
  },

  "2-4": {
    slug: "learn_2-4",
    title: "Level 2-4. 유동비율·부채비율 계산과 해석",
    description: "유동비율과 부채비율을 계산하고 재무 안정성을 판단하는 법을 이해합니다.",
  },

  "2-5": {
    slug: "learn_2-5",
    title: "BONUS. 주주들의 자본이 더 안정적인 이유",
    description: "부채와 자본의 차이를 비교하며 주식자본이 안정적 자본으로 인정받는 이유를 이해합니다.",
  },

  // ------------------ LEVEL 3 ------------------ //

    "3-1": {
    slug: "learn_3-1",
    title: "Level 3-1. 매출에서 순이익까지의 흐름",
    description:
      "매출 → 비용 → 이익으로 이어지는 손익계산서의 흐름을 이해합니다.",
  },

  "3-2": {
    slug: "learn_3-2",
    title: "Level 3-2. 주요 이익 지표(영업이익·EBITDA 등)의 정의와 활용",
    description:
      "매출총이익, 영업이익, EBITDA 등 주요 이익 지표의 의미와 활용법을 이해합니다.",
  },

  "3-3": {
    slug: "learn_3-3",
    title: "Level 3-3. 산업 평균 대비 수익성 비교",
    description:
      "영업이익률·순이익률을 산업 평균과 비교하여 기업의 경쟁력을 판단하는 법을 이해합니다.",
  },

  // ------------------ LEVEL 4 ------------------ //

    "4-1": {
    slug: "learn_4-1",
    title: "Level 4-1. 현금흐름표의 구조와 세 가지 활동",
    description:
      "현금흐름표의 구성과 영업·투자·재무활동현금흐름의 관계를 이해합니다.",
  },

  "4-2": {
    slug: "learn_4-2",
    title: "Level 4-2. 영업활동현금흐름의 분석과 해석",
    description:
      "영업활동현금흐름의 정의와 계산 구조, 운전자본 변동을 통해 본업의 현금 창출력을 이해합니다.",
  },

  "4-3": {
    slug: "learn_4-3",
    title: "Level 4-3. 투자활동현금흐름의 해석과 성장 단계 분석",
    description:
      "투자활동현금흐름이 설비·R&D·M&A 투자와 성장 단계에서 어떤 의미를 갖는지 이해합니다.",
  },

  "4-4": {
    slug: "learn_4-4",
    title: "Level 4-4. 재무활동현금흐름과 자본 구조 변화",
    description:
      "재무활동현금흐름을 통해 차입·상환·배당 등 자본 구조 변화를 해석하는 법을 이해합니다.",
  },

  "4-5": {
    slug: "learn_4-5",
    title: "Level 4-5. 잉여현금흐름(Free Cash Flow)과 자금자립성 분석",
    description:
      "잉여현금흐름(FCF)의 정의와 계산식을 통해 기업의 자금자립성과 배당·부채상환 여력을 이해합니다.",
  },

  // ------------------ LEVEL 5 ------------------ //

  "5-1": {
    slug: "learn_5-1",
    title: "Level 5-1. 세 재무제표의 연결 구조 이해",
    description:
      "손익계산서·현금흐름표·재무상태표가 하나의 흐름으로 연결되는 구조를 이해합니다.",
  },

  "5-2": {
    slug: "learn_5-2",
    title: "Level 5-2. ROE와 WACC로 보는 기업의 수익성",
    description:
      "ROE와 WACC의 개념을 비교하며 기업이 자본비용을 이기고 가치를 창출하는지를 이해합니다.",
  },

} as const;

export default function LearningDetailPage() {
  const { lessonId } = useParams<{ lessonId: string }>();

  const meta = lessonId ? LESSON_MAP[lessonId as keyof typeof LESSON_MAP] : undefined;

  if (!meta) {
    return (
      <div className="p-10 text-sm text-[var(--muted-foreground)]">
        존재하지 않는 학습 콘텐츠입니다.
      </div>
    );
  }

  // 현재 lesson이 속한 레벨 찾기
  const currentLevel = LEVELS.find((level) =>
    level.lessons.includes(lessonId)
  );

  // 현재 lesson의 인덱스 찾기
  const currentIndex = currentLevel
    ? currentLevel.lessons.indexOf(lessonId)
    : -1;

  // 이전 lesson 찾기
  const prevLessonId =
    currentLevel && currentIndex !== -1 && currentIndex > 0
      ? currentLevel.lessons[currentIndex - 1]
      : null;

  // 다음 lesson 찾기
  const nextLessonId =
    currentLevel && currentIndex !== -1 && currentIndex < currentLevel.lessons.length - 1
      ? currentLevel.lessons[currentIndex + 1]
      : null;

  // 마지막 lesson인지 확인
  const isLastLesson = !nextLessonId;

  return (
    <MarkdownLesson
      slug={meta.slug}
      title={meta.title}
      description={meta.description}
      nextLessonId={nextLessonId}
      prevLessonId={prevLessonId}
      isLastLesson={isLastLesson}
    />
  );
}
