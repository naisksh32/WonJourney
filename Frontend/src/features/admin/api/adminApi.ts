import apiClient from "@/lib/apiClient";

export interface AdminStats {
  users: {
    total: number;
    new_today: number;
    active_sessions: number;
  };
  news: {
    total: number;
    new_today: number;
  };
  portfolios: {
    total: number;
    new_today: number;
  };
  themes: {
    total: number;
    user_interests: number;
  };
  assets: {
    total: number;
  };
  redis: {
    keys: number;
  };
}

export interface User {
  id: number;
  email: string | null;
  name: string | null;
  oauth_provider: string | null;
  created_at: string | null;
  portfolio_count: number;
  interest_count: number;
}

export interface News {
  id: number;
  title: string | null;
  keyword: string | null;
  created_at: string | null;
  url: string | null;
}

export interface Portfolio {
  id: number;
  name: string;
  user_id: number;
  user_name: string | null;
  user_email: string | null;
  created_at: string | null;
}

export interface Theme {
  id: number;
  keyword: string;
  user_count: number;
  stock_count: number;
}

export interface Session {
  id: number;
  session_id: string;
  user_id: number | null;
  user_name: string | null;
  user_email: string | null;
  expired_at: string | null;
}

export async function getAdminStats(): Promise<AdminStats> {
  const res = await apiClient.get<{ status: string; data: AdminStats }>("/v1/admin/stats");
  return res.data.data;
}

export async function getAllUsers(skip = 0, limit = 50): Promise<{
  users: User[];
  total: number;
  skip: number;
  limit: number;
}> {
  const res = await apiClient.get<{
    status: string;
    data: {
      users: User[];
      total: number;
      skip: number;
      limit: number;
    };
  }>("/v1/admin/users", { params: { skip, limit } });
  return res.data.data;
}

export async function getAllNews(skip = 0, limit = 50): Promise<{
  news: News[];
  total: number;
  skip: number;
  limit: number;
}> {
  const res = await apiClient.get<{
    status: string;
    data: {
      news: News[];
      total: number;
      skip: number;
      limit: number;
    };
  }>("/v1/admin/news", { params: { skip, limit } });
  return res.data.data;
}

export async function getAllPortfolios(skip = 0, limit = 50): Promise<{
  portfolios: Portfolio[];
  total: number;
  skip: number;
  limit: number;
}> {
  const res = await apiClient.get<{
    status: string;
    data: {
      portfolios: Portfolio[];
      total: number;
      skip: number;
      limit: number;
    };
  }>("/v1/admin/portfolios", { params: { skip, limit } });
  return res.data.data;
}

export async function getAllThemes(): Promise<{
  themes: Theme[];
  total: number;
}> {
  const res = await apiClient.get<{
    status: string;
    data: {
      themes: Theme[];
      total: number;
    };
  }>("/v1/admin/themes");
  return res.data.data;
}

export async function getAllSessions(skip = 0, limit = 100): Promise<{
  sessions: Session[];
  total: number;
  skip: number;
  limit: number;
}> {
  const res = await apiClient.get<{
    status: string;
    data: {
      sessions: Session[];
      total: number;
      skip: number;
      limit: number;
    };
  }>("/v1/admin/sessions", { params: { skip, limit } });
  return res.data.data;
}

export interface LSTMParams {
  hidden_size: number;
  num_layers: number;
  lookback: number;
  learning_rate: number;
  epochs: number;
  batch_size: number;
  dropout: number;
}

export async function getLSTMParams(): Promise<LSTMParams> {
  const res = await apiClient.get<{ status: string; data: LSTMParams }>("/v1/admin/lstm/params");
  return res.data.data;
}

export async function updateLSTMParams(params: LSTMParams): Promise<{
  message: string;
  params: LSTMParams;
}> {
  const res = await apiClient.post<{
    status: string;
    data: {
      message: string;
      params: LSTMParams;
    };
  }>("/v1/admin/lstm/params", params);
  return res.data.data;
}

export async function resetLSTMParams(): Promise<{
  message: string;
  params: LSTMParams;
}> {
  const res = await apiClient.post<{
    status: string;
    data: {
      message: string;
      params: LSTMParams;
    };
  }>("/v1/admin/lstm/params/reset");
  return res.data.data;
}

