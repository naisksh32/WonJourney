import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { normalizeApiError, logError } from "@/utils/errorHandler";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
  headers: { "Content-Type": "application/json" },
  timeout: 30000, // 30초 타임아웃 (백엔드 개선으로 단축)
});

// 요청 인터셉터: 세션 ID 자동 추가
apiClient.interceptors.request.use(
  (config) => {
    const sessionId = localStorage.getItem("session_id");
    if (sessionId) {
      config.headers["Session-Id"] = sessionId;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 응답 인터셉터: 전역 에러 처리 (다른 기능에 영향 주지 않도록)
apiClient.interceptors.response.use(
  (response) => {
    // 성공 응답은 그대로 반환
    return response;
  },
  (error: AxiosError) => {
    // 에러를 표준화하여 로깅
    const normalizedError = normalizeApiError(error);
    
    // 401, 403은 인증 문제이므로 조용히 처리 (각 컴포넌트에서 처리)
    if (normalizedError.status === 401 || normalizedError.status === 403) {
      // 조용히 처리 (로그만)
    } else {
      // 기타 오류는 로깅
      logError("apiClient", error, {
        url: error.config?.url,
        method: error.config?.method,
      });
    }
    
    // 에러를 그대로 전달하여 각 컴포넌트에서 개별 처리하도록 함
    return Promise.reject(error);
  }
);

export default apiClient;
