import apiClient from "@/lib/apiClient";

export interface MarketOverviewResponse {
  kospi: {
    index_code: string;
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
    volume: number;
  } | null;
  kosdaq: {
    index_code: string;
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
    volume: number;
  } | null;
  us_market: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
  dow_jones: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
  nasdaq: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
  exchange_rate: {
    currency: string;
    rate: number;
    change: number;
    change_rate: number;
  } | null;
  dollar_index: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
}

export async function getMarketOverview(): Promise<MarketOverviewResponse> {
  try {
    console.log("[marketApi] 시장 개요 API 호출 시작");
    const response = await apiClient.get<{ data: MarketOverviewResponse }>("/v1/market/overview");
    console.log("[marketApi] 시장 개요 API 응답:", {
      status: response.status,
      hasData: !!response.data,
      data: response.data,
    });
    
    if (!response.data || !response.data.data) {
      console.error("[marketApi] 응답 데이터가 없습니다:", response.data);
      throw new Error("응답 데이터가 없습니다");
    }
    
    return response.data.data;
  } catch (error: any) {
    console.error("[marketApi] 시장 개요 API 호출 실패:", {
      error,
      message: error.message,
      response: error.response?.data,
      status: error.response?.status,
    });
    throw error;
  }
}

export interface MarketOverviewWithChartResponse extends MarketOverviewResponse {
  kospi?: {
    index_code: string;
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
    volume: number;
    chart_data?: Array<{ date: string; price: number }>;
  } | null;
  kosdaq?: {
    index_code: string;
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
    volume: number;
    chart_data?: Array<{ date: string; price: number }>;
  } | null;
  us_market?: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
    chart_data?: Array<{ date: string; price: number }>;
  } | null;
  dow_jones?: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
  nasdaq?: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
  exchange_rate?: {
    currency: string;
    rate: number;
    change: number;
    change_rate: number;
    chart_data?: Array<{ date: string; price: number }>;
  } | null;
  dollar_index?: {
    index_name: string;
    price: number;
    change: number;
    change_rate: number;
  } | null;
}

export async function getMarketOverviewWithChart(): Promise<MarketOverviewWithChartResponse> {
  try {
    console.log("[marketApi] 시장 개요 + 차트 API 호출 시작");
    const response = await apiClient.get<{ data: MarketOverviewWithChartResponse }>("/v1/market/overview-with-chart");
    console.log("[marketApi] 시장 개요 + 차트 API 응답:", {
      status: response.status,
      hasData: !!response.data,
      data: response.data,
    });
    console.log("[marketApi] 응답 전체 구조:", JSON.stringify(response.data, null, 2));
    
    if (!response.data || !response.data.data) {
      console.error("[marketApi] 응답 데이터가 없습니다:", response.data);
      throw new Error("응답 데이터가 없습니다");
    }
    
    const result = response.data.data;
    console.log("[marketApi] 파싱된 데이터:", JSON.stringify(result, null, 2));
    console.log("[marketApi] 코스피 데이터:", result.kospi);
    console.log("[marketApi] 코스닥 데이터:", result.kosdaq);
    
    return result;
  } catch (error: any) {
    console.error("[marketApi] 시장 개요 + 차트 API 호출 실패:", {
      error,
      message: error.message,
      response: error.response?.data,
      status: error.response?.status,
    });
    // 실패 시 기본 API로 폴백
    return getMarketOverview();
  }
}

export interface WeatherResponse {
  city: string;
  temperature: number;
  description: string;
  icon: string;
  humidity: number;
  wind_speed: number;
}

export async function getWeather(city: string = "Seoul"): Promise<WeatherResponse | null> {
  try {
    console.log("[marketApi] 날씨 API 호출:", `/v1/market/weather?city=${city}`);
    const response = await apiClient.get<{ status: string; data: WeatherResponse | null }>(`/v1/market/weather?city=${city}`);
    console.log("[marketApi] 날씨 API 응답:", response.data);
    
    // 응답 구조 확인: {status: 'success', data: WeatherResponse | null}
    const weatherData = response.data?.data;
    
    if (!weatherData || (typeof weatherData === 'object' && 'status' in weatherData)) {
      // 날씨 데이터가 없어도 정상적인 경우 (API 키 미설정 등)
      console.log("[marketApi] 날씨 데이터를 사용할 수 없습니다 (API 키 미설정 또는 일시적 오류)");
      return null;
    }
    return weatherData;
  } catch (error: any) {
    // 404나 다른 에러는 조용히 처리 (날씨는 선택적 기능)
    if (error.response?.status === 404) {
      console.log("[marketApi] 날씨 API 엔드포인트를 찾을 수 없습니다");
      return null;
    }
    console.error("[marketApi] 날씨 데이터 조회 실패:", error);
    console.error("[marketApi] 에러 상세:", {
      message: error.message,
      response: error.response?.data,
      status: error.response?.status,
    });
    return null;
  }
}

