import apiClient from "@/lib/apiClient";
import { logError, normalizeApiError, getUserFriendlyErrorMessage } from "@/utils/errorHandler";
import type { Theme, UserInterest, UserInfo } from "../types/user";

export const userApi = {
  // 현재 사용자 정보 조회
  getMe: async (): Promise<UserInfo> => {
    try {
      const response = await apiClient.get("/v1/users/me");
      return response.data.data;
    } catch (error: any) {
      logError("userApi.getMe", error);
      throw error;
    }
  },

  // 모든 테마 조회
  getThemes: async (): Promise<Theme[]> => {
    try {
      const response = await apiClient.get("/v1/users/themes");
      
      if (!response.data || !response.data.data) {
        throw new Error("테마 데이터를 불러올 수 없습니다.");
      }
      
      return response.data.data;
    } catch (error: any) {
      logError("userApi.getThemes", error);
      throw error;
    }
  },

  // 사용자 관심 산업 조회
  getInterests: async (): Promise<UserInterest[]> => {
    try {
      const response = await apiClient.get("/v1/users/interests");
      return response.data.data || [];
    } catch (error: any) {
      // 404 에러는 관심 산업이 없는 것으로 간주 (최초 로그인)
      if (error.response?.status === 404) {
        return [];
      }
      logError("userApi.getInterests", error);
      throw error;
    }
  },

  // 사용자 관심 산업 저장
  saveInterests: async (themeIds: number[]): Promise<void> => {
    try {
      await apiClient.post("/v1/users/interests", {
        theme_ids: themeIds,
      });
    } catch (error: any) {
      logError("userApi.saveInterests", error, { themeIds });
      throw error;
    }
  },

  // 사용자 관심 산업 삭제
  deleteInterests: async (): Promise<void> => {
    try {
      await apiClient.delete("/v1/users/interests");
    } catch (error: any) {
      logError("userApi.deleteInterests", error);
      throw error;
    }
  },
};

