import React, { useState, useEffect } from "react";
import { X, XCircle } from "lucide-react";
import { Button } from "antd";
import { userApi } from "../api/userApi";
import type { Theme } from "../types/user";

interface InterestSelectionModalProps {
  isOpen: boolean;
  onClose: () => void;
  onComplete: () => void;
  isFirstTime?: boolean; // 최초 로그인 여부
}

const MAX_SELECTION = 10;

// 하드코딩된 테마 목록 (25개)
const HARDCODED_THEMES: Theme[] = [
  { id: 1, keyword: "IT" },
  { id: 2, keyword: "건설/건축" },
  { id: 3, keyword: "금속" },
  { id: 4, keyword: "금융" },
  { id: 5, keyword: "기계" },
  { id: 6, keyword: "디스플레이" },
  { id: 7, keyword: "모바일" },
  { id: 8, keyword: "모빌리티" },
  { id: 9, keyword: "반도체" },
  { id: 10, keyword: "방산" },
  { id: 11, keyword: "배터리" },
  { id: 12, keyword: "뷰티" },
  { id: 13, keyword: "식품" },
  { id: 14, keyword: "에너지" },
  { id: 15, keyword: "엔터" },
  { id: 16, keyword: "우주" },
  { id: 17, keyword: "운송" },
  { id: 18, keyword: "인프라" },
  { id: 19, keyword: "재료" },
  { id: 20, keyword: "전기" },
  { id: 21, keyword: "제약" },
  { id: 22, keyword: "질병" },
  { id: 23, keyword: "항공선박" },
  { id: 24, keyword: "화학" },
  { id: 25, keyword: "환경" },
];

export default function InterestSelectionModal({
  isOpen,
  onClose,
  onComplete,
  isFirstTime = false,
}: InterestSelectionModalProps) {
  const [themes, setThemes] = useState<Theme[]>([]);
  const [selectedThemeIds, setSelectedThemeIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 테마 목록 및 사용자 관심 산업 로드
  useEffect(() => {
    if (isOpen) {
      console.log("[InterestSelectionModal] 모달 열림, 데이터 로드 시작");
      loadAllData();
    } else {
      // 모달이 닫히면 상태 초기화
      setThemes([]);
      setSelectedThemeIds([]);
      setError(null);
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen]);

  const loadAllData = async () => {
    setError(null);
    
    // 하드코딩된 테마 목록은 즉시 설정 (로딩 없음)
    console.log("[InterestSelectionModal] 하드코딩된 테마 목록 사용:", HARDCODED_THEMES.length, "개");
    setThemes(HARDCODED_THEMES);
    setLoading(false); // 테마 목록은 즉시 사용 가능하므로 로딩 종료
    
    // 관심 산업은 백그라운드에서 로드 (로딩 표시 없이)
    try {
      const interests = await userApi.getInterests();
      console.log("[InterestSelectionModal] 관심 산업 로드 성공:", interests);
      
      const themeIds = interests.map((i) => i.theme_keyword);
      console.log("[InterestSelectionModal] 선택된 테마 ID:", themeIds);
      setSelectedThemeIds(themeIds);
    } catch (err: any) {
      // 최초 로그인 시 관심 산업이 없을 수 있음 (404는 정상)
      if (isFirstTime || err.response?.status === 404) {
        console.log("[InterestSelectionModal] 최초 로그인 또는 관심 산업 없음 (정상)");
        setSelectedThemeIds([]);
      } else {
        console.error("[InterestSelectionModal] 관심 산업 로드 실패:", err);
        setError("관심 산업을 불러오는데 실패했습니다.");
        setSelectedThemeIds([]);
      }
    }
  };

  const toggleTheme = (themeId: number) => {
    setSelectedThemeIds((prev: number[]) => {
      if (prev.includes(themeId)) {
        // 이미 선택된 경우 제거
        return prev.filter((id: number) => id !== themeId);
      } else {
        // 최대 개수 제한
        if (prev.length >= MAX_SELECTION) {
          setError(`최대 ${MAX_SELECTION}개까지 선택할 수 있습니다.`);
          // 3초 후 에러 메시지 자동 제거
          setTimeout(() => setError(null), 3000);
          return prev;
        }
        return [...prev, themeId];
      }
    });
  };

  const removeTheme = (themeId: number) => {
    setSelectedThemeIds((prev: number[]) => prev.filter((id: number) => id !== themeId));
  };

  const clearAll = () => {
    setSelectedThemeIds([]);
  };

  const handleSave = async () => {
    if (selectedThemeIds.length === 0) {
      setError("최소 1개 이상의 관심 산업을 선택해주세요.");
      return;
    }

    if (selectedThemeIds.length > MAX_SELECTION) {
      setError(`최대 ${MAX_SELECTION}개까지 선택할 수 있습니다.`);
      return;
    }

    try {
      // 선택된 테마의 ID와 keyword를 함께 로그로 출력
      const selectedThemes = selectedThemeIds.map(id => {
        const theme = themes.find(t => t.id === id);
        return { id, keyword: theme?.keyword || "알 수 없음" };
      });
      console.log("[InterestSelectionModal] 관심 산업 저장 시작:");
      console.log("[InterestSelectionModal] 선택된 테마 (ID, Keyword):", selectedThemes);
      console.log("[InterestSelectionModal] 전달할 theme_ids:", selectedThemeIds);
      
      setSaving(true);
      setError(null);
      
      await userApi.saveInterests(selectedThemeIds);
      console.log("[InterestSelectionModal] 관심 산업 저장 성공:", selectedThemes);
      
      onComplete();
    } catch (err: any) {
      console.error("[InterestSelectionModal] 관심 산업 저장 실패:", err);
      console.error("[InterestSelectionModal] 에러 상세:", {
        message: err.message,
        response: err.response?.data,
        status: err.response?.status,
      });
      setError(
        err.response?.data?.message || "관심 산업 저장에 실패했습니다."
      );
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* 배경 오버레이 */}
      <div
        className="absolute inset-0 bg-black/50 backdrop-blur-sm"
        onClick={!isFirstTime ? onClose : undefined}
      />

      {/* 모달 컨텐츠 */}
      <div className="relative bg-surface rounded-2xl shadow-2xl w-full max-w-2xl p-8 m-4 max-h-[90vh] overflow-y-auto">
        {/* 닫기 버튼 (최초 로그인 시 비활성화) */}
        {!isFirstTime && (
          <button
            onClick={onClose}
            className="absolute top-4 right-4 text-muted-foreground hover:text-foreground transition-colors"
          >
            <X className="w-6 h-6" />
          </button>
        )}

        {/* 헤더 */}
        <div className="text-center mb-6">
          <h2 className="text-2xl font-bold text-foreground mb-2">
            {isFirstTime
              ? "관심있던 산업을 선택해주세요!"
              : "관심 산업 수정하기"}
          </h2>
          <p className="text-base text-muted-foreground">
            {isFirstTime
              ? "저희가 빠르게 정보를 모아드릴게요"
              : "관심 키워드를 선택해주세요"}
          </p>
        </div>

        {/* 에러 메시지 */}
        {error && (
          <div className="mb-4 p-3 bg-status-danger border border-[var(--status-danger)]/30 rounded-lg">
            <p className="text-sm text-[var(--status-danger)]">{error}</p>
          </div>
        )}

        {/* 선택된 키워드 표시 영역 (이미지 참고) */}
        {selectedThemeIds.length > 0 && (
          <div className="mb-6 p-4 bg-muted rounded-lg">
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm font-medium text-foreground">
                등록된 키워드 {selectedThemeIds.length}/{MAX_SELECTION}
              </p>
              <button
                onClick={clearAll}
                className="text-xs text-muted-foreground hover:text-foreground transition-colors"
              >
                전체삭제
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {selectedThemeIds.map((themeId: number) => {
                const theme = themes.find((t: Theme) => t.id === themeId);
                return (
                  <span
                    key={themeId}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-muted rounded-md text-sm text-foreground"
                  >
                    {theme?.keyword}
                    <button
                      onClick={(e: React.MouseEvent) => {
                        e.stopPropagation();
                        removeTheme(themeId);
                      }}
                      className="hover:bg-accent rounded-full p-0.5 transition-colors"
                    >
                      <XCircle className="w-3.5 h-3.5 text-muted-foreground" />
                    </button>
                  </span>
                );
              })}
            </div>
          </div>
        )}

        {/* 테마 목록 - 그리드 형태 (이미지 참고) */}
        {loading ? (
          <div className="flex flex-col items-center justify-center py-12">
            <div className="text-muted-foreground mb-2">로딩 중...</div>
            {error && (
              <div className="text-sm text-[var(--status-danger)] mt-2">{error}</div>
            )}
          </div>
        ) : themes.length === 0 && !error ? (
          <div className="flex items-center justify-center py-12">
            <div className="text-muted-foreground">테마 데이터가 없습니다.</div>
          </div>
        ) : (
          <div className="mb-6">
            <p className="text-sm font-medium text-foreground mb-3">관심 키워드를 선택해주세요</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
              {themes.map((theme: Theme) => {
                const isSelected = selectedThemeIds.includes(theme.id);
                const isMaxReached = selectedThemeIds.length >= MAX_SELECTION && !isSelected;
                return (
                  <button
                    key={theme.id}
                    onClick={() => toggleTheme(theme.id)}
                    disabled={isMaxReached}
                    className={`
                      px-4 py-3 rounded-lg border-2 transition-all
                      text-sm font-medium
                      ${
                        isSelected
                          ? "bg-[var(--wj-pastel-blue)] text-[var(--wj-blue)] border-[var(--wj-blue)]/30"
                          : isMaxReached
                          ? "bg-muted border-[var(--border)] text-muted-foreground cursor-not-allowed"
                          : "bg-surface border-[var(--border)] text-foreground hover:bg-surface-elevated"
                      }
                    `}
                  >
                    {theme.keyword}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* 버튼 */}
        <div className="flex gap-3">
          {!isFirstTime && (
            <Button
              variant="outline"
              onClick={onClose}
              className="flex-1"
              disabled={saving}
            >
              취소
            </Button>
          )}
          <Button
            onClick={handleSave}
            className="flex-1"
            disabled={saving || selectedThemeIds.length === 0}
          >
            {saving
              ? "저장 중..."
              : isFirstTime
              ? "회원가입 완료"
              : "저장하기"}
          </Button>
        </div>
      </div>
    </div>
  );
}

