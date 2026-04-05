/**
 * 비동기 작업을 위한 커스텀 훅
 */
import { useState, useCallback, useEffect, useRef } from 'react';
import { normalizeApiError, getUserFriendlyErrorMessage, logError } from '@/utils/errorHandler';

export interface UseAsyncOptions<T> {
  immediate?: boolean; // 즉시 실행 여부
  onSuccess?: (data: T) => void;
  onError?: (error: Error) => void;
  resetOnExecute?: boolean; // 실행 시 이전 상태 초기화 여부
}

export interface UseAsyncResult<T> {
  data: T | null;
  error: Error | null;
  loading: boolean;
  execute: (...args: any[]) => Promise<T | undefined>;
  reset: () => void;
}

/**
 * 비동기 함수를 쉽게 다룰 수 있는 훅
 */
export function useAsync<T>(
  asyncFunction: (...args: any[]) => Promise<T>,
  options: UseAsyncOptions<T> = {}
): UseAsyncResult<T> {
  const { immediate = false, onSuccess, onError, resetOnExecute = true } = options;
  
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [loading, setLoading] = useState<boolean>(immediate);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const execute = useCallback(
    async (...args: any[]): Promise<T | undefined> => {
      if (resetOnExecute) {
        setError(null);
        setData(null);
      }
      setLoading(true);

      try {
        const result = await asyncFunction(...args);
        
        if (mountedRef.current) {
          setData(result);
          setError(null);
          onSuccess?.(result);
        }
        
        return result;
      } catch (err: any) {
        const normalizedError = normalizeApiError(err);
        const errorMessage = getUserFriendlyErrorMessage(normalizedError);
        const error = new Error(errorMessage);
        
        if (mountedRef.current) {
          setError(error);
          setData(null);
          logError('useAsync', err);
          onError?.(error);
        }
        
        throw error;
      } finally {
        if (mountedRef.current) {
          setLoading(false);
        }
      }
    },
    [asyncFunction, onSuccess, onError, resetOnExecute]
  );

  const reset = useCallback(() => {
    setData(null);
    setError(null);
    setLoading(false);
  }, []);

  useEffect(() => {
    if (immediate) {
      execute();
    }
  }, [immediate]); // execute는 의존성에서 제외 (안정성)

  return { data, error, loading, execute, reset };
}
