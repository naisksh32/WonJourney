// frontend/src/features/fs/utils.ts

/**
 * 1. 금융업 식별 키워드 리스트 (하드코딩)
 * 이 단어들이 포함된 기업은 재무제표 구조가 다르므로 별도 처리합니다.
 */
export const FINANCIAL_KEYWORDS = [
  "금융",
  "은행",
  "증권",
  "생명",
  "화재",
  "보험",
  "카드",
  "캐피탈",
  "투자",
  "리츠",
  "스팩",
  "SPAC",
  "에셋",
  "신탁",
  "저축"
];

/**
 * 2. 금융업 판별 함수
 * 업종(industry) 정보가 없어도 기업 이름(name)을 분석하여 금융업 여부를 판단합니다.
 * @param name - 기업 이름 (필수)
 * @returns true면 금융업, false면 일반 기업
 */
export function isFinancialSector(industry: string | undefined | null, name: string): boolean {
  
  // 2순위: 업종 정보가 없거나 불확실하면, 기업 이름으로 확인 (비상 대책)
  if (name && typeof name === 'string') {
    if (FINANCIAL_KEYWORDS.some(keyword => name.includes(keyword))) {
      return true;
    }
  }

  return false;
}

/**
 * 3. 금액 포맷팅 함수 (기존 기능 유지)
 * 큰 숫자를 '조', '억' 단위로 변환하여 가독성을 높입니다.
 */
export function formatCurrency(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  if (value === 0) return '0';

  const absValue = Math.abs(value);

  // 1조 이상
  if (absValue >= 1000000000000) {
    return `${(value / 1000000000000).toFixed(1)}조`;
  }
  // 1억 이상
  if (absValue >= 100000000) {
    return `${(value / 100000000).toFixed(0)}억`; // 억 단위는 소수점 없이 깔끔하게
  }
  // 100만 이상
  if (absValue >= 1000000) {
    return `${(value / 1000000).toFixed(0)}백만`;
  }

  // 그 외 작은 숫자는 3자리 콤마
  return value.toLocaleString();
}