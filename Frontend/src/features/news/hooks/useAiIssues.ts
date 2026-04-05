// src/features/news/hooks/useAiIssues.ts

import { useEffect, useState, useMemo } from "react";
import { mockAiIssues } from "../mock/mockAiIssues";
import { useNews } from "../contexts/NewsContext";
import type { IndustrySection, NewsArticle } from "../types/news";

export function useAiIssues() {
  // 전역 Context에서 뉴스 데이터 가져오기
  const { news, userInterests, isLoading: contextLoading, error: contextError } = useNews();
  
  const [sections, setSections] = useState<IndustrySection[]>([]);
  const [updatedAt, setUpdatedAt] = useState("2025-11-12 기준 (mock)");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  useEffect(() => {
    const processNews = () => {
      try {
        setLoading(contextLoading);
        setError(contextError);
        
        if (contextLoading) {
          return; // 아직 로딩 중이면 처리하지 않음
        }
        
        if (contextError) {
          setError(contextError);
          setSections([]);
          return;
        }
        
        // Context에서 가져온 뉴스 데이터 사용 (50개 제한 없이 전체 사용)
        const newsList = news || [];
          
        if (newsList.length === 0) {
          // 뉴스가 없는 경우 빈 섹션
          setSections([]);
          setUpdatedAt(new Date().toLocaleDateString("ko-KR"));
          return;
        }

          // 뉴스를 theme_keyword(themes.keyword)별로 그룹화
          // theme_keyword가 없는 뉴스는 제외 (기업명으로 섹션이 생기는 것을 방지)
          const newsByTheme = newsList.reduce((acc, news) => {
            // theme_keyword가 있으면 사용, 없으면 건너뛰기
            if (!news.theme_keyword) {
              return acc;
            }
            const theme = news.theme_keyword;
            if (!acc[theme]) {
              acc[theme] = [];
            }
            acc[theme].push(news);
            return acc;
          }, {} as Record<string, NewsArticle[]>);

          // 사용자가 선택한 관심 산업만 섹션으로 표시
          // interests는 이미 themes.keyword (산업 카테고리)이므로 그대로 사용
          const allThemes = new Set<string>();
          
          // 사용자가 선택한 관심 산업만 추가 (뉴스가 없어도 섹션으로 표시)
        userInterests.forEach(interest => {
            // 산업 카테고리만 추가 (기업명이 아닌지 확인)
            if (interest && typeof interest === 'string') {
              allThemes.add(interest);
            }
          });


          // IndustrySection 형태로 변환
          const newSections: IndustrySection[] = Array.from(allThemes).map(
            (theme, index) => {
              const articles = newsByTheme[theme] || [];
              
              return {
                id: index + 1,
                category: theme,
              issues: articles.map((article) => {
                // 감성 분석 결과 디버깅
                if (article.sentiment) {
                  console.log(`[useAiIssues] 뉴스 ID ${article.id} 감성 분석 결과:`, article.sentiment);
                } else {
                  console.log(`[useAiIssues] 뉴스 ID ${article.id} 감성 분석 결과 없음`);
                }
                
                return {
                  id: article.id,
                  category: theme,
                  title: article.title || "제목 없음",
                  summary: article.summary || "",
                  meta: article.created_at
                    ? new Date(article.created_at).toLocaleDateString("ko-KR")
                    : "날짜 없음",
                  body: article.body || article.summary || "",
                  url: article.url || undefined,
                  sentiment: article.sentiment || null, // 감성 분석 결과
                  followUpQuestions: [], // 백엔드에서 제공하지 않으면 빈 배열
                  question: article.question || null, // 퀴즈 질문
                  answer: (article.answer === "O" || article.answer === "X") ? article.answer : null, // 정답
                  commentary: article.commentary || null, // 해설
                };
              }),
              };
            }
          );

          setSections(newSections);
          setUpdatedAt(new Date().toLocaleDateString("ko-KR"));
      } catch (e: any) {
        setError(e.message || "뉴스 데이터 처리 중 오류가 발생했습니다.");
          setSections([]);
      } finally {
        setLoading(false);
      }
    };

    processNews();
  }, [news, userInterests, contextLoading, contextError, refreshTrigger]);

  // 관심 산업 수정 후 기존 데이터 재처리 (DB에 새 뉴스가 없으므로 API 호출 없이 재처리만)
  const refresh = () => {
    // refreshTrigger만 증가시켜서 기존 데이터를 다시 처리
    setRefreshTrigger((prev: number) => prev + 1);
  };

  return { sections, updatedAt, loading, error, userInterests, refresh };
}
