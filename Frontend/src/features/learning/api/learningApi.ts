import apiClient from "@/lib/apiClient";

export interface LearningProgressResponse {
  completed_lessons: string[]; // 완료한 레슨 ID 배열 (예: ["1-0", "1-1", "2-1"])
  total_lessons: number;
  progress_percent: number;
}

/**
 * 학습 진도 조회
 */
export async function getLearningProgress(): Promise<LearningProgressResponse> {
  try {
    const response = await apiClient.get<{ data: LearningProgressResponse }>("/v1/study/progress/status");
    return response.data.data;
  } catch (error: any) {
    console.error("[LearningProgress] 학습 진도 조회 실패:", error);
    // 기본값 반환 (진도 없음)
    return {
      completed_lessons: [],
      total_lessons: 0,
      progress_percent: 0,
    };
  }
}

