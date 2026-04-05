import { useNavigate } from "react-router-dom";
import React, { useState, useEffect } from "react";
import { Card, Progress, Steps, Button, Badge } from "antd";
import { CheckCircleOutlined, PlayCircleOutlined, LockOutlined } from "@ant-design/icons";
import { getLearningProgress } from "../api/learningApi";

// 학습 콘텐츠 메타데이터
const LESSON_MAP = {
  // ------------------ LEVEL 1 ------------------ //
  "1-0": {
    slug: "learn_1-0",
    title: "재무제표를 공부하기 전에 알아야 할 '사업 구조'",
    description: "재무제표를 보기 전에 사업 구조와 매출의 근원을 이해합니다.",
  },
  "1-1": {
    slug: "learn_1-1",
    title: "재무제표의 3대 구성요소",
    description: "재무상태표·손익계산서·현금흐름표의 역할과 연결 관계를 이해합니다.",
  },
  "1-2": {
    slug: "learn_1-2",
    title: "회계의 기본 등식 이해",
    description: "'자산 = 부채 + 자본'이라는 기본 등식을 통해 자산·부채·자본의 의미를 정리합니다.",
  },
  "1-3": {
    slug: "learn_1-3",
    title: "재무제표를 보는 순서와 기본 접근법",
    description: "재무제표를 읽는 순서와 각 표에서 무엇을 먼저 볼지에 대한 기본 관점을 정리합니다.",
  },
  "1-4": {
    slug: "learn_1-4",
    title: "BONUS. 회계 작성 시 반드시 알아야 할 핵심 원칙",
    description: "재무제표가 작성되는 회계 원칙을 이해하고 장부상 이익과 현금의 차이를 파악합니다.",
  },

  // ------------------ LEVEL 2 ------------------ //
  "2-1": {
    slug: "learn_2-1",
    title: "자산의 구성: 유동자산과 비유동자산",
    description: "유동자산과 비유동자산의 차이를 이해하고 기업의 자산 구조를 해석합니다.",
  },
  "2-2": {
    slug: "learn_2-2",
    title: "부채의 구성: 유동부채와 비유동부채",
    description: "부채의 만기 구조를 이해하고 유동부채·비유동부채의 의미를 파악합니다.",
  },
  "2-3": {
    slug: "learn_2-3",
    title: "자본 항목의 구성",
    description: "자본의 구성요소와 기업의 자립도를 보여주는 자본 구조를 이해합니다.",
  },
  "2-4": {
    slug: "learn_2-4",
    title: "유동비율·부채비율 계산과 해석",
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
    title: "매출에서 순이익까지의 흐름",
    description: "매출 → 비용 → 이익으로 이어지는 손익계산서의 흐름을 이해합니다.",
  },
  "3-2": {
    slug: "learn_3-2",
    title: "주요 이익 지표(영업이익·EBITDA 등)의 정의와 활용",
    description: "매출총이익, 영업이익, EBITDA 등 주요 이익 지표의 의미와 활용법을 이해합니다.",
  },
  "3-3": {
    slug: "learn_3-3",
    title: "산업 평균 대비 수익성 비교",
    description: "영업이익률·순이익률을 산업 평균과 비교하여 기업의 경쟁력을 판단하는 법을 이해합니다.",
  },

  // ------------------ LEVEL 4 ------------------ //
  "4-1": {
    slug: "learn_4-1",
    title: "현금흐름표의 구조와 세 가지 활동",
    description: "현금흐름표의 구성과 영업·투자·재무활동현금흐름의 관계를 이해합니다.",
  },
  "4-2": {
    slug: "learn_4-2",
    title: "영업활동현금흐름의 분석과 해석",
    description: "영업활동현금흐름의 정의와 계산 구조, 운전자본 변동을 통해 본업의 현금 창출력을 이해합니다.",
  },
  "4-3": {
    slug: "learn_4-3",
    title: "투자활동현금흐름의 해석과 성장 단계 분석",
    description: "투자활동현금흐름이 설비·R&D·M&A 투자와 성장 단계에서 어떤 의미를 갖는지 이해합니다.",
  },
  "4-4": {
    slug: "learn_4-4",
    title: "재무활동현금흐름과 자본 구조 변화",
    description: "재무활동현금흐름을 통해 차입·상환·배당 등 자본 구조 변화를 해석하는 법을 이해합니다.",
  },
  "4-5": {
    slug: "learn_4-5",
    title: "잉여현금흐름(Free Cash Flow)과 자금자립성 분석",
    description: "잉여현금흐름(FCF)의 정의와 계산식을 통해 기업의 자금자립성과 배당·부채상환 여력을 이해합니다.",
  },

  // ------------------ LEVEL 5 ------------------ //
  "5-1": {
    slug: "learn_5-1",
    title: "세 재무제표의 연결 구조 이해",
    description: "손익계산서·현금흐름표·재무상태표가 하나의 흐름으로 연결되는 구조를 이해합니다.",
  },
  "5-2": {
    slug: "learn_5-2",
    title: "ROE와 WACC로 보는 기업의 수익성",
    description: "ROE와 WACC의 개념을 비교하며 기업이 자본비용을 이기고 가치를 창출하는지를 이해합니다.",
  },
} as const;

// 레벨별 구조 정의
const LEVELS = [
  {
    level: 1,
    title: "Level 1. 기초 이해",
    description: "재무제표의 기본 개념과 구조를 이해합니다.",
    lessons: ["1-0", "1-1", "1-2", "1-3", "1-4"],
  },
  {
    level: 2,
    title: "Level 2. 재무상태표",
    description: "자산, 부채, 자본의 구성과 재무 안정성을 분석합니다.",
    lessons: ["2-1", "2-2", "2-3", "2-4", "2-5"],
  },
  {
    level: 3,
    title: "Level 3. 손익계산서",
    description: "매출, 이익, 비용 구조를 이해하고 수익성을 해석합니다.",
    lessons: ["3-1", "3-2", "3-3"],
  },
  {
    level: 4,
    title: "Level 4. 현금흐름표",
    description: "현금의 흐름을 파악하고 기업의 현금 창출력을 분석합니다.",
    lessons: ["4-1", "4-2", "4-3", "4-4", "4-5"],
  },
  {
    level: 5,
    title: "Level 5. 실전 분석",
    description: "재무제표를 종합적으로 분석하고 투자 판단에 활용합니다.",
    lessons: ["5-1", "5-2"],
  },
];

export default function LearningPage() {
  const navigate = useNavigate();
  const [selectedLevel, setSelectedLevel] = useState(1);
  const [completedLessons, setCompletedLessons] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  
  // 학습 진도 데이터 가져오기
  useEffect(() => {
    const fetchProgress = async () => {
      try {
        setIsLoading(true);
        const progress = await getLearningProgress();
        setCompletedLessons(progress.completed_lessons || []);
      } catch (error) {
        console.error("[LearningPage] 학습 진도 조회 실패:", error);
        setCompletedLessons([]);
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchProgress();
  }, []);
  
  // 전체 레슨 수 계산
  const totalLessons = LEVELS.reduce((sum, level) => sum + level.lessons.length, 0);
  const completedCount = completedLessons.length;
  const overallProgress = totalLessons > 0 ? Math.round((completedCount / totalLessons) * 100) : 0;
  
  // 레벨별 진행 상황 계산
  const levelProgress = LEVELS.map(level => {
    const completedInLevel = level.lessons.filter(lessonId => 
      completedLessons.includes(lessonId)
    ).length;
    const progress = level.lessons.length > 0 
      ? Math.round((completedInLevel / level.lessons.length) * 100) 
      : 0;
    const isCompleted = completedInLevel === level.lessons.length;
    const isStarted = completedInLevel > 0;
    
    return {
      ...level,
      completed: completedInLevel,
      progress,
      isCompleted,
      isStarted,
    };
  });
  
  // Steps 아이템 생성
  const stepItems = LEVELS.map((level, index) => {
    const progress = levelProgress[index];
    const isCurrent = selectedLevel === level.level;
    
    // 이전 레벨이 완료되었는지 확인
    const prevLevelsCompleted = index === 0 || 
      levelProgress.slice(0, index).every(l => l.isCompleted);
    
    let status: "wait" | "process" | "finish" | "error" = "wait";
    if (progress.isCompleted) {
      status = "finish";
    } else if (isCurrent && prevLevelsCompleted) {
      status = "process";
    } else if (progress.isStarted) {
      status = "process";
    }
    
    return {
      title: (
        <div className="flex items-center gap-2">
          <span className="font-semibold text-foreground">Level {level.level}</span>
          {progress.isCompleted && <CheckCircleOutlined className="text-[var(--status-success)]" />}
        </div>
      ),
      description: (
        <div className="mt-2">
          <div className="text-xs text-muted-foreground mb-1">{level.title.replace(`Level ${level.level}. `, '')}</div>
          <div className="flex items-center gap-2">
            <Progress 
              percent={progress.progress} 
              size="small" 
              showInfo={false}
              strokeColor={progress.isCompleted ? "var(--status-success)" : "var(--brand-main)"}
              strokeWidth={6}
              style={{ 
                width: `${(level.lessons.length / 5) * 100}%`,
                minWidth: '60px',
                maxWidth: '100%'
              }}
            />
            <div className="text-xs text-muted-foreground whitespace-nowrap">
              {progress.completed}/{level.lessons.length} 완료
            </div>
          </div>
        </div>
      ),
      status,
    };
  });
  
  const currentLevel = LEVELS.find((level) => level.level === selectedLevel)!;
  const currentLevelProgress = levelProgress.find(l => l.level === selectedLevel)!;

  return (
    <div className="p-6 md:p-10 font-['Noto Sans KR','Wooridaum']">
      {/* Steps로 레벨 진행 상황 표시 */}
      <Card className="mb-8" title="학습 단계">
        <div className="learning-steps-wrapper">
          <Steps
            items={stepItems}
            current={selectedLevel - 1}
            onChange={(current) => setSelectedLevel(current + 1)}
            direction="horizontal"
            responsive={true}
          />
        </div>
        <style>{`
          .learning-steps-wrapper .ant-steps-item {
            flex: 0 0 auto !important;
            min-width: 0 !important;
          }
          .learning-steps-wrapper .ant-steps-item:nth-child(1) {
            flex: 1 0 0 !important;
          }
          .learning-steps-wrapper .ant-steps-item:nth-child(2) {
            flex: 1 0 0 !important;
          }
          .learning-steps-wrapper .ant-steps-item:nth-child(3) {
            flex: 0.6 0 0 !important;
          }
          .learning-steps-wrapper .ant-steps-item:nth-child(4) {
            flex: 1 0 0 !important;
          }
          .learning-steps-wrapper .ant-steps-item:nth-child(5) {
            flex: 0.4 0 0 !important;
          }
          .learning-steps-wrapper .ant-steps-item-tail {
            flex: 1 1 auto !important;
          }
        `}</style>
      </Card>

      {/* 학습 카드들 */}
      <div className="grid gap-5 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3">
        {currentLevel.lessons.map((lessonId, index) => {
          const lesson = LESSON_MAP[lessonId as keyof typeof LESSON_MAP];
          const isBonusLesson = lesson.title.includes("BONUS");
          const isCompleted = completedLessons.includes(lessonId);
          const isLocked = selectedLevel > 1 && 
            !levelProgress[selectedLevel - 2]?.isCompleted && 
            index === 0;

          return (
            <Card
              key={lessonId}
              className="hover:shadow-lg transition-all cursor-pointer"
              onClick={() => !isLocked && navigate(`/app/learning/${lessonId}`)}
              title={
                <div className="flex items-center gap-3">
                  {isBonusLesson ? (
                    <Badge 
                      count="BONUS" 
                      style={{ backgroundColor: 'var(--wj-yellow)' }}
                    />
                  ) : (
                    <span className="text-lg font-semibold text-foreground">
                      {String(index + 1).padStart(2, '0')}
                    </span>
                  )}
                  <div className="flex items-center gap-2 flex-1">
                    <h3 className="text-base font-semibold text-foreground line-clamp-1 flex-1">
                      {isBonusLesson ? lesson.title.replace(/^BONUS\.\s*/i, '') : lesson.title}
                    </h3>
                    {isCompleted && (
                      <Badge 
                        status="success" 
                        text={<span className="text-xs text-[var(--status-success)]">완료</span>}
                      />
                    )}
                    {isLocked && (
                      <LockOutlined className="text-muted-foreground" />
                    )}
                  </div>
                </div>
              }
            >
              <div className="space-y-3">
                {/* 설명 */}
                <p className="text-sm text-muted-foreground line-clamp-3 min-h-[4rem]">
                  {lesson.description}
                </p>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
