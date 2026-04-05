// src/features/news/types/news.ts

export type IndustryCategory = "자동차" | "반도체" | "바이오" | string;

/**
 * 백엔드 JSON 구조
 */
export interface ArticleFollowUpQuestion {
  context: string;
  question: string;
}

export interface ArticleGroqSummary {
  summary: string;
  background: string;
  key_topic: string;
  follow_up_questions: ArticleFollowUpQuestion[];
}

export interface CrawledArticle {
  title: string;
  url: string;
  body: string;
  groq_summary: ArticleGroqSummary;
}

export type CrawledArticleList = CrawledArticle[];

/**
 * 프론트에서 사용하는 정제된 데이터 구조
 */
export interface NewsIssue {
  id: number;
  category: IndustryCategory;
  title: string;
  summary: string;
  meta: string;
  body: string; // 모달에서 표시
  url?: string;
  sentiment?: Record<string, "긍정" | "부정" | "중립"> | null; // {기업명: "긍정"/"부정"/"중립"}

  followUpQuestions: ArticleFollowUpQuestion[]; // 생각해볼 점
  question?: string | null; // 퀴즈 질문
  answer?: "O" | "X" | null; // 정답 (enum('O','X'))
  commentary?: string | null; // 해설
}

export interface IndustrySection {
  id: number;
  category: IndustryCategory;
  issues: NewsIssue[];
}

export interface AiIssuesResponse {
  sections: IndustrySection[];
  updatedAt: string;
}

// 백엔드 API 응답 타입
export interface NewsArticle {
  id: number;
  keyword?: string | null; // 기업명
  theme_keyword?: string | null; // themes.keyword (분류용)
  industry?: string | null; // 하위 호환성을 위해 유지
  news?: any | null; // JSON 형태의 뉴스 데이터
  created_at?: string | null;
  title?: string | null;
  body?: string | null;
  url?: string | null;
  summary?: string | null;
  key_topic?: string | null;
  background?: string | null;
  context_1?: string | null;
  question_1?: string | null;
  context_2?: string | null;
  question_2?: string | null;
  question?: string | null; // 단일 질문
  answer?: "O" | "X" | null; // 정답 (enum('O','X'))
  commentary?: string | null; // 해설
  sentiment?: Record<string, "긍정" | "부정" | "중립"> | null; // {기업명: "긍정"/"부정"/"중립"}
}

export interface NewsListResponse {
  news: NewsArticle[];
  total: number;
  user_interests: string[];
}

export interface NewsApiResponse {
  status: string;
  data: NewsListResponse;
}