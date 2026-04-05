// 사용자 정보 타입
export interface User {
  id: string;
  nickname: string;
}

// 카카오 로그인 응답 타입
export interface KakaoAuthResponse {
  access_token: string;
  token_type: string;
  refresh_token: string;
  expires_in: number;
  scope?: string;
  refresh_token_expires_in: number;
}

// 카카오 사용자 정보 응답 타입
export interface KakaoUserResponse {
  id: number;
  connected_at: string;
  properties?: {
    nickname: string;
    profile_image?: string;
    thumbnail_image?: string;
  };
  kakao_account?: {
    email?: string;
    email_needs_agreement?: boolean;
    is_email_valid?: boolean;
    is_email_verified?: boolean;
  };
}

