// src/features/news/api/newsApi.ts
import apiClient from "@/lib/apiClient";
import { logError, normalizeApiError } from "@/utils/errorHandler";
import type { AiIssuesResponse, NewsApiResponse } from "../types/news";

// 간단한 메모리 캐시 (5분 유지)
const newsCache = new Map<string, { data: NewsApiResponse; timestamp: number }>();
const CACHE_DURATION = 5 * 60 * 1000; // 5분

function getCacheKey(keyword?: string, limit?: number): string {
  return `news_${keyword || 'curated'}_${limit || 50}`;
}

function getCached(key: string): NewsApiResponse | null {
  const cached = newsCache.get(key);
  if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
    return cached.data;
  }
  newsCache.delete(key);
  return null;
}

function setCache(key: string, data: NewsApiResponse): void {
  newsCache.set(key, { data, timestamp: Date.now() });
}

// 캐시 무효화 함수 (관심 산업 변경 시 사용)
export function clearNewsCache(): void {
  newsCache.clear();
}

export async function fetchAiIssues(): Promise<AiIssuesResponse> {
  // TODO: 백엔드에서 맞는 엔드포인트로 수정
  const res = await apiClient.get<AiIssuesResponse>("/news/ai-issues");
  return res.data;
}

/**
 * 사용자의 관심 산업에 맞는 뉴스 기사를 조회합니다.
 */
export async function fetchUserCuratedNews(limit?: number): Promise<NewsApiResponse> {
  // 캐시 확인
  const cacheKey = getCacheKey(undefined, limit);
  const cached = getCached(cacheKey);
  if (cached) {
    return cached;
  }
  
  try {
    const params = limit ? { limit } : {};
    const url = "/v1/news/";  // trailing slash 추가 (백엔드 라우터가 "/"로 정의됨)
    
    const res = await apiClient.get<NewsApiResponse>(url, { params });
    
    if (res.data) {
      // 캐시에 저장
      setCache(cacheKey, res.data);
    }
    
    return res.data;
  } catch (error: any) {
    logError("newsApi.fetchUserCuratedNews", error, { limit });
    throw error;
  }
}

/**
 * 이전 뉴스들을 조회합니다 (페이지네이션 지원).
 */
export async function fetchOlderNews(
  beforeDate?: string,
  limit?: number,
  offset?: number
): Promise<NewsApiResponse> {
  console.log("[newsApi] fetchOlderNews 호출 시작", { beforeDate, limit, offset });
  
  try {
    const params: any = {};
    if (beforeDate) params.before_date = beforeDate;
    if (limit) params.limit = limit;
    if (offset) params.offset = offset;
    
    const url = "/v1/news/older";
    console.log("[newsApi] API 요청:", { url, params });
    
    const res = await apiClient.get<NewsApiResponse>(url, { params });
    console.log("[newsApi] API 응답 수신:", {
      status: res.status,
      hasData: !!res.data,
      total: res.data?.data?.total,
    });
    
    return res.data;
  } catch (error: any) {
    console.error("[newsApi] ❌ 이전 뉴스 조회 실패:", {
      error,
      message: error.message,
      response: error.response?.data,
      status: error.response?.status,
    });
    throw error;
  }
}

/**
 * 키워드(기업명/주식명)로 뉴스를 검색합니다.
 */
export async function searchNewsByKeyword(
  keyword: string,
  limit?: number,
  days?: number
): Promise<NewsApiResponse> {
  // 캐시 확인 (days 파라미터는 캐시 키에 포함하지 않음 - 최신 데이터 우선)
  const cacheKey = getCacheKey(keyword, limit);
  const cached = getCached(cacheKey);
  if (cached && !days) { // days가 있으면 캐시 사용 안 함 (최신 데이터 필요)
    return cached;
  }
  
  try {
    const params: any = { keyword };
    if (limit) params.limit = limit;
    if (days) params.days = days;
    
    const url = "/v1/news/search";
    const res = await apiClient.get<NewsApiResponse>(url, { params });
    
    // 캐시에 저장 (days가 없을 때만)
    if (res.data && !days) {
      setCache(cacheKey, res.data);
    }
    
    return res.data;
  } catch (error: any) {
    logError("newsApi.searchNewsByKeyword", error, { keyword, limit, days });
    throw error;
  }
}