/**
 * 성능 측정 및 모니터링 유틸리티
 */

export interface PerformanceTimerResult {
  operationName: string;
  totalTime: number;
  stages: Record<string, number>;
}

/**
 * 성능 측정 클래스
 * 여러 단계의 성능을 개별적으로 측정
 */
export class PerformanceTimer {
  private operationName: string;
  private startTime: number;
  private stages: Record<string, number> = {};
  private currentStage: string | null = null;
  private currentStageStart: number | null = null;

  constructor(operationName: string) {
    this.operationName = operationName;
    this.startTime = performance.now();
  }

  start(stageName: string): void {
    if (this.currentStage) {
      this.end(this.currentStage);
    }
    this.currentStage = stageName;
    this.currentStageStart = performance.now();
  }

  end(stageName?: string): void {
    const stage = stageName || this.currentStage;
    if (stage && this.currentStageStart !== null) {
      const elapsed = performance.now() - this.currentStageStart;
      if (!this.stages[stage]) {
        this.stages[stage] = 0;
      }
      this.stages[stage] += elapsed;
      this.currentStage = null;
      this.currentStageStart = null;
    }
  }

  getResult(): PerformanceTimerResult {
    const totalTime = performance.now() - this.startTime;
    return {
      operationName: this.operationName,
      totalTime,
      stages: { ...this.stages },
    };
  }

  logSummary(thresholdMs: number = 1000): void {
    const result = this.getResult();
    console.log(`✅ [${result.operationName}] 전체 완료: ${result.totalTime.toFixed(2)}ms`);
    
    Object.entries(result.stages).forEach(([stage, elapsed]) => {
      if (elapsed > thresholdMs) {
        console.warn(`  ⚠️ ${stage}: ${elapsed.toFixed(2)}ms`);
      } else {
        console.debug(`  - ${stage}: ${elapsed.toFixed(2)}ms`);
      }
    });
    
    if (result.totalTime > thresholdMs * 2) {
      console.warn(`⚠️ [${result.operationName}] 전체 처리 시간이 ${thresholdMs * 2}ms 초과: ${result.totalTime.toFixed(2)}ms`);
    }
  }
}

/**
 * 함수 실행 시간을 측정하는 데코레이터 (고차 함수)
 */
export function measurePerformance<T extends (...args: any[]) => any>(
  fn: T,
  operationName?: string,
  thresholdMs: number = 1000
): T {
  const opName = operationName || fn.name || 'Unknown';
  
  return ((...args: Parameters<T>) => {
    const start = performance.now();
    try {
      const result = fn(...args);
      
      // Promise인 경우
      if (result instanceof Promise) {
        return result.finally(() => {
          const elapsed = performance.now() - start;
          if (elapsed > thresholdMs) {
            console.warn(`⚠️ [${opName}] 실행 시간이 ${thresholdMs}ms 초과: ${elapsed.toFixed(2)}ms`);
          } else {
            console.debug(`✅ [${opName}] 실행 완료: ${elapsed.toFixed(2)}ms`);
          }
        });
      }
      
      // 동기 함수인 경우
      const elapsed = performance.now() - start;
      if (elapsed > thresholdMs) {
        console.warn(`⚠️ [${opName}] 실행 시간이 ${thresholdMs}ms 초과: ${elapsed.toFixed(2)}ms`);
      } else {
        console.debug(`✅ [${opName}] 실행 완료: ${elapsed.toFixed(2)}ms`);
      }
      
      return result;
    } catch (error) {
      const elapsed = performance.now() - start;
      console.error(`❌ [${opName}] 실행 실패 (${elapsed.toFixed(2)}ms):`, error);
      throw error;
    }
  }) as T;
}
