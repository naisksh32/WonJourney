// 카카오 OAuth 서비스

const KAKAO_CLIENT_ID = import.meta.env.VITE_KAKAO_CLIENT_ID;
const KAKAO_REDIRECT_URI = import.meta.env.VITE_KAKAO_REDIRECT_URI;

/**
 * 카카오 로그인 페이지로 리다이렉트
 */
export const redirectToKakaoLogin = () => {
  const kakaoAuthUrl = `https://kauth.kakao.com/oauth/authorize?client_id=${KAKAO_CLIENT_ID}&redirect_uri=${KAKAO_REDIRECT_URI}&response_type=code`;
  window.location.href = kakaoAuthUrl;
};

/**
 * 인가 코드로 액세스 토큰 요청
 */
export const getKakaoToken = async (code: string) => {
  const response = await fetch("https://kauth.kakao.com/oauth/token", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
    },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      client_id: KAKAO_CLIENT_ID,
      redirect_uri: KAKAO_REDIRECT_URI,
      code,
    }),
  });

  if (!response.ok) {
    throw new Error("카카오 토큰 요청 실패");
  }

  return response.json();
};

/**
 * 액세스 토큰으로 사용자 정보 요청
 */
export const getKakaoUserInfo = async (accessToken: string) => {
  const response = await fetch("https://kapi.kakao.com/v2/user/me", {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
    },
  });

  if (!response.ok) {
    throw new Error("카카오 사용자 정보 요청 실패");
  }

  return response.json();
};

/**
 * 로그아웃
 */
export const kakaoLogout = async (accessToken: string) => {
  const response = await fetch("https://kapi.kakao.com/v1/user/logout", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!response.ok) {
    throw new Error("카카오 로그아웃 실패");
  }

  return response.json();
};

