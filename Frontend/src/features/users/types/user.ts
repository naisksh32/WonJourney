export interface Theme {
  id: number;
  keyword: string;
}

export interface UserInterest {
  id: number;
  user_id: number;
  theme_keyword: number;
  created_at: string;
}

export interface UserInfo {
  id: number;
  name: string;
  email?: string;
  has_interests: boolean;
}

