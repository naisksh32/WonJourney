// src/features/news/mock/mockAiIssues.ts

import type {
  CrawledArticleList,
  IndustryCategory,
  IndustrySection,
  NewsIssue,
} from "../types/news";

import 자동차Raw from "./자동차_Article_2025-11-12.json";
import 반도체Raw from "./반도체_Article_2025-11-12.json";

const 자동차Articles = 자동차Raw as CrawledArticleList;
const 반도체Articles = 반도체Raw as CrawledArticleList;

/**
 * CrawledArticle[] → IndustrySection
 */
function mapArticlesToSection(
  category: IndustryCategory,
  articles: CrawledArticleList,
  sectionId: number,
  takeCount: number = 3
): IndustrySection {
  const issues: NewsIssue[] = articles.slice(0, takeCount).map((article, idx) => ({
    id: idx + 1,
    category,

    title: article.title,
    summary: article.groq_summary.summary,
    meta: article.groq_summary.key_topic,

    body: article.body,
    url: article.url,

    followUpQuestions: article.groq_summary.follow_up_questions,
  }));

  return {
    id: sectionId,
    category,
    issues,
  };
}

export const mockAiIssues: IndustrySection[] = [
  mapArticlesToSection("자동차", 자동차Articles, 1),
  mapArticlesToSection("반도체", 반도체Articles, 2),
];
