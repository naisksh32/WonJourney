import { Card, Progress } from "antd";
import { GraduationCap } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { getLearningProgress } from "../api/learningApi";

// 전체 레슨 정보 (LearningPage와 동일)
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

export default function LearningProgressCard() {
  const navigate = useNavigate();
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
        console.error("[LearningProgressCard] 학습 진도 조회 실패:", error);
        setCompletedLessons([]);
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchProgress();
  }, []);
  
  // 전체 레슨 수 계산
  const totalLessons = LEVELS.reduce((sum, level) => sum + level.lessons.length, 0);
  
  // 완료한 레슨 수
  const completedCount = completedLessons.length;
  
  // 진도율 계산 (0-100)
  const progressPercent = totalLessons > 0 ? Math.round((completedCount / totalLessons) * 100) : 0;
  
  // 레벨별 완료 수 계산
  const levelProgress = LEVELS.map(level => {
    const completedInLevel = level.lessons.filter(lessonId => 
      completedLessons.includes(lessonId)
    ).length;
    return {
      level: level.level,
      title: level.title,
      total: level.lessons.length,
      completed: completedInLevel,
      progress: level.lessons.length > 0 
        ? Math.round((completedInLevel / level.lessons.length) * 100) 
        : 0,
    };
  });

  return (
    <Card
      className="w-full cursor-pointer hover:shadow-lg transition-all"
      onClick={() => navigate("/app/learning")}
      title={
        <div className="flex items-center gap-2">
          <GraduationCap className="h-5 w-5 text-[var(--brand-main)]" />
          <span className="font-semibold text-foreground">학습 진도</span>
        </div>
      }
      loading={isLoading}
    >
      <div className="space-y-4">
        {/* 전체 진도율 */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-muted-foreground">전체 진도율</span>
            <span className="text-lg font-bold text-[var(--brand-main)]">
              {progressPercent}%
            </span>
          </div>
          <Progress
            percent={progressPercent}
            strokeColor={{
              '0%': 'var(--brand-main)',
              '100%': 'var(--brand-sub2)',
            }}
            showInfo={false}
          />
          <div className="flex items-center justify-between mt-1 text-xs text-muted-foreground">
            <span>완료: {completedCount}개</span>
            <span>전체: {totalLessons}개</span>
          </div>
        </div>

        {/* 레벨별 진도 */}
        <div className="space-y-2 pt-2 border-t border-border">
          <div className="text-xs font-semibold text-muted-foreground mb-2">레벨별 진도</div>
          {levelProgress.map((level) => (
            <div key={level.level} className="space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-xs text-foreground">
                  Level {level.level} ({level.completed}/{level.total})
                </span>
                <span className="text-xs font-medium text-[var(--brand-main)]">
                  {level.progress}%
                </span>
              </div>
              <Progress
                percent={level.progress}
                strokeColor="var(--brand-main)"
                showInfo={false}
                size="small"
              />
            </div>
          ))}
        </div>

        {/* 학습하기 버튼 */}
        <div className="pt-2">
          <button
            className="w-full py-2 rounded-lg bg-[var(--brand-main)] text-white hover:bg-[var(--brand-sub2)] transition-colors font-medium"
            onClick={(e) => {
              e.stopPropagation();
              navigate("/app/learning");
            }}
          >
            학습하기 →
          </button>
        </div>
      </div>
    </Card>
  );
}

