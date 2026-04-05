/**
 * 에러 핸들링 유틸리티
 */

export interface ApiError {
  message: string;
  status?: number;
  code?: string;
  details?: any;
}

/**
 * API 에러를 표준화된 형식으로 변환
 */
export function normalizeApiError(error: any): ApiError {
  if (error.response) {
    // Axios 에러 (서버 응답 있음)
    const { status, data } = error.response;
    return {
      message: data?.error?.description || data?.message || error.message || '알 수 없는 오류가 발생했습니다.',
      status,
      code: data?.error?.code,
      details: data,
    };
  } else if (error.request) {
    // 네트워크 오류 (요청은 보냈지만 응답 없음)
    return {
      message: '네트워크 오류가 발생했습니다. 연결을 확인해주세요.',
      details: error.message,
    };
  } else {
    // 기타 오류
    return {
      message: error.message || '알 수 없는 오류가 발생했습니다.',
      details: error,
    };
  }
}

/**
 * 에러 메시지를 사용자 친화적으로 변환
 */
export function getUserFriendlyErrorMessage(error: ApiError): string {
  if (error.status === 401 || error.status === 403) {
    return '인증이 필요합니다. 다시 로그인해주세요.';
  }
  if (error.status === 404) {
    return '요청한 데이터를 찾을 수 없습니다.';
  }
  if (error.status === 500) {
    return '서버 오류가 발생했습니다. 잠시 후 다시 시도해주세요.';
  }
  if (error.status && error.status >= 500) {
    return '서버 오류가 발생했습니다. 잠시 후 다시 시도해주세요.';
  }
  
  return error.message || '오류가 발생했습니다.';
}

/**
 * 에러를 안전하게 로깅
 */
export function logError(context: string, error: any, additionalInfo?: Record<string, any>): void {
  const normalizedError = normalizeApiError(error);
  console.error(`[${context}] ❌ 오류 발생:`, {
    message: normalizedError.message,
    status: normalizedError.status,
    code: normalizedError.code,
    ...additionalInfo,
  });
  
  // 개발 환경에서만 상세 정보 출력
  if (import.meta.env.DEV) {
    console.error(`[${context}] 상세 정보:`, normalizedError.details);
  }
}
