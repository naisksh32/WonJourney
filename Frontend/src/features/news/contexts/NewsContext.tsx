// src/features/news/contexts/NewsContext.tsx
import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from "react";
import { fetchUserCuratedNews } from "../api/newsApi";
import type { NewsArticle, NewsApiResponse } from "../types/news";
import { useAuth } from "@/features/auth/contexts/AuthContext";

interface NewsContextType {
  // 뉴스 데이터
  news: NewsArticle[];
  userInterests: string[];
  
  // 상태
  isLoading: boolean;
  error: string | null;
  lastFetched: number | null; // 마지막으로 가져온 시간 (timestamp)
  
  // 액션
  getNewsByLimit: (limit: number) => NewsArticle[]; // 필요한 만큼만 반환
}

const NewsContext = createContext<NewsContextType | undefined>(undefined);

const INITIAL_FETCH_LIMIT = undefined; // limit 없음 - 모든 뉴스 조회 (이전 일자 포함)

export function NewsProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [userInterests, setUserInterests] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastFetched, setLastFetched] = useState<number | null>(null);

  // 뉴스 데이터 가져오기
  const loadNews = useCallback(async () => {
    if (!user) {
      console.log("[NewsContext] 사용자 정보 없음, 뉴스 로드 스킵");
      return;
    }

    try {
      setIsLoading(true);
      setError(null);
      console.log("[NewsContext] 📰 뉴스 데이터 로드 시작 (전역)");
      
      const response: NewsApiResponse = await fetchUserCuratedNews(INITIAL_FETCH_LIMIT);
      
      if (response.status === "success" && response.data) {
        const newsList = response.data.news || [];
        const interests = response.data.user_interests || [];
        
        setNews(newsList);
        setUserInterests(interests);
        setLastFetched(Date.now());
        
        console.log("[NewsContext] ✅ 뉴스 데이터 로드 완료:", {
          newsCount: newsList.length,
          interestsCount: interests.length,
        });
      } else {
        throw new Error("뉴스 데이터 형식이 올바르지 않습니다.");
      }
    } catch (err: any) {
      console.error("[NewsContext] ❌ 뉴스 로드 실패:", err);
      
      // 네트워크 오류인 경우 더 자세한 로그
      if (err.code === 'ERR_NETWORK' || err.message === 'Network Error') {
        console.error("[NewsContext] 네트워크 오류 상세:", {
          code: err.code,
          message: err.message,
          config: err.config,
          request: err.request,
        });
        setError("네트워크 연결 오류가 발생했습니다. 서버 상태를 확인해주세요.");
      } else {
        setError(err.message || "뉴스를 불러오는 데 실패했습니다.");
      }
      
      // 에러가 발생해도 빈 배열로 설정하여 앱이 크래시되지 않도록 함
      setNews([]);
      setUserInterests([]);
    } finally {
      setIsLoading(false);
    }
  }, [user]);

  // 필요한 만큼만 뉴스 반환 (홈페이지는 10개, 뉴스 페이지는 50개 등)
  const getNewsByLimit = useCallback((limit: number): NewsArticle[] => {
    return news.slice(0, limit);
  }, [news]);

  // 사용자 로그인 시 뉴스 자동 로드
  useEffect(() => {
    if (user) {
      // 사용자가 있으면 즉시 로드
      loadNews();
    } else {
      // 사용자가 없으면 초기화
      setNews([]);
      setUserInterests([]);
      setLastFetched(null);
    }
  }, [user, loadNews]);

  // 자동 새로고침 제거: DB 뉴스는 하루에 한 번만 업데이트되므로 불필요

  const value: NewsContextType = {
    news,
    userInterests,
    isLoading,
    error,
    lastFetched,
    getNewsByLimit,
  };

  return <NewsContext.Provider value={value}>{children}</NewsContext.Provider>;
}

export function useNews() {
  const context = useContext(NewsContext);
  
  if (context === undefined) {
    throw new Error("useNews는 NewsProvider 내부에서만 사용할 수 있습니다.");
  }
  
  return context;
}

