import React, { useState, useEffect } from "react";
import {
  Card,
  Typography,
  Tabs,
  Table,
  Space,
  Statistic,
  Row,
  Col,
  Spin,
  Tag,
  Button,
  message,
  Badge,
} from "antd";
import {
  Users,
  Newspaper,
  Database,
  BarChart3,
  Settings,
  Shield,
  FolderKanban,
  Tag as TagIcon,
  Activity,
  TrendingUp,
  FileText,
  Brain,
} from "lucide-react";
import {
  getAdminStats,
  getAllUsers,
  getAllNews,
  getAllPortfolios,
  getAllThemes,
  getAllSessions,
  getLSTMParams,
  updateLSTMParams,
  resetLSTMParams,
  type AdminStats,
  type User,
  type News,
  type Portfolio,
  type Theme,
  type Session,
  type LSTMParams,
} from "@/features/admin/api/adminApi";

const { Title, Text } = Typography;

const AdminPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [activeTab, setActiveTab] = useState("dashboard");

  // 각 탭별 데이터
  const [users, setUsers] = useState<User[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersTotal, setUsersTotal] = useState(0);

  const [news, setNews] = useState<News[]>([]);
  const [newsLoading, setNewsLoading] = useState(false);
  const [newsTotal, setNewsTotal] = useState(0);

  const [portfolios, setPortfolios] = useState<Portfolio[]>([]);
  const [portfoliosLoading, setPortfoliosLoading] = useState(false);
  const [portfoliosTotal, setPortfoliosTotal] = useState(0);

  const [themes, setThemes] = useState<Theme[]>([]);
  const [themesLoading, setThemesLoading] = useState(false);

  const [sessions, setSessions] = useState<Session[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);
  const [sessionsTotal, setSessionsTotal] = useState(0);

  // LSTM 파라미터 상태
  const [lstmParams, setLstmParams] = useState<LSTMParams | null>(null);
  const [lstmParamsLoading, setLstmParamsLoading] = useState(false);
  const [lstmParamsSaving, setLstmParamsSaving] = useState(false);

  // 통계 데이터 로드
  useEffect(() => {
    const loadStats = async () => {
      try {
        setLoading(true);
        const data = await getAdminStats();
        setStats(data);
      } catch (error: any) {
        message.error(`통계 로드 실패: ${error.message}`);
      } finally {
        setLoading(false);
      }
    };
    loadStats();
  }, []);

  // 탭별 데이터 로드
  useEffect(() => {
    const loadTabData = async () => {
      switch (activeTab) {
        case "users":
          await loadUsers();
          break;
        case "news":
          await loadNews();
          break;
        case "portfolios":
          await loadPortfolios();
          break;
        case "themes":
          await loadThemes();
          break;
        case "sessions":
          await loadSessions();
          break;
        case "lstm":
          await loadLSTMParams();
          break;
      }
    };
    loadTabData();
  }, [activeTab]);

  const loadUsers = async (skip = 0, limit = 50) => {
    try {
      setUsersLoading(true);
      const data = await getAllUsers(skip, limit);
      setUsers(data.users);
      setUsersTotal(data.total);
    } catch (error: any) {
      message.error(`사용자 목록 로드 실패: ${error.message}`);
    } finally {
      setUsersLoading(false);
    }
  };

  const loadNews = async (skip = 0, limit = 50) => {
    try {
      setNewsLoading(true);
      const data = await getAllNews(skip, limit);
      setNews(data.news);
      setNewsTotal(data.total);
    } catch (error: any) {
      message.error(`뉴스 목록 로드 실패: ${error.message}`);
    } finally {
      setNewsLoading(false);
    }
  };

  const loadPortfolios = async (skip = 0, limit = 50) => {
    try {
      setPortfoliosLoading(true);
      const data = await getAllPortfolios(skip, limit);
      setPortfolios(data.portfolios);
      setPortfoliosTotal(data.total);
    } catch (error: any) {
      message.error(`포트폴리오 목록 로드 실패: ${error.message}`);
    } finally {
      setPortfoliosLoading(false);
    }
  };

  const loadThemes = async () => {
    try {
      setThemesLoading(true);
      const data = await getAllThemes();
      setThemes(data.themes);
    } catch (error: any) {
      message.error(`테마 목록 로드 실패: ${error.message}`);
    } finally {
      setThemesLoading(false);
    }
  };

  const loadSessions = async (skip = 0, limit = 100) => {
    try {
      setSessionsLoading(true);
      const data = await getAllSessions(skip, limit);
      setSessions(data.sessions);
      setSessionsTotal(data.total);
    } catch (error: any) {
      message.error(`세션 목록 로드 실패: ${error.message}`);
    } finally {
      setSessionsLoading(false);
    }
  };

  const refreshStats = async () => {
    try {
      const data = await getAdminStats();
      setStats(data);
      message.success("통계가 새로고침되었습니다.");
    } catch (error: any) {
      message.error(`통계 새로고침 실패: ${error.message}`);
    }
  };

  const loadLSTMParams = async () => {
    try {
      setLstmParamsLoading(true);
      const data = await getLSTMParams();
      setLstmParams(data);
    } catch (error: any) {
      message.error(`LSTM 파라미터 로드 실패: ${error.message}`);
    } finally {
      setLstmParamsLoading(false);
    }
  };

  const handleSaveLSTMParams = async () => {
    if (!lstmParams) return;
    
    try {
      setLstmParamsSaving(true);
      await updateLSTMParams(lstmParams);
      message.success("LSTM 파라미터가 저장되었습니다.");
    } catch (error: any) {
      message.error(`LSTM 파라미터 저장 실패: ${error.message}`);
    } finally {
      setLstmParamsSaving(false);
    }
  };

  const handleResetLSTMParams = async () => {
    try {
      setLstmParamsSaving(true);
      const data = await resetLSTMParams();
      setLstmParams(data.params);
      message.success("LSTM 파라미터가 기본값으로 리셋되었습니다.");
    } catch (error: any) {
      message.error(`LSTM 파라미터 리셋 실패: ${error.message}`);
    } finally {
      setLstmParamsSaving(false);
    }
  };

  // 테이블 컬럼 정의
  const userColumns = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
    },
    {
      title: "이름",
      dataIndex: "name",
      key: "name",
    },
    {
      title: "이메일",
      dataIndex: "email",
      key: "email",
    },
    {
      title: "OAuth 제공자",
      dataIndex: "oauth_provider",
      key: "oauth_provider",
      render: (provider: string) => (
        <Tag color={provider === "kakao" ? "orange" : "blue"}>{provider || "-"}</Tag>
      ),
    },
    {
      title: "포트폴리오",
      dataIndex: "portfolio_count",
      key: "portfolio_count",
      align: "center" as const,
    },
    {
      title: "관심 산업",
      dataIndex: "interest_count",
      key: "interest_count",
      align: "center" as const,
    },
    {
      title: "가입일",
      dataIndex: "created_at",
      key: "created_at",
      render: (date: string) => (date ? new Date(date).toLocaleDateString("ko-KR") : "-"),
    },
  ];

  const newsColumns = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
    },
    {
      title: "제목",
      dataIndex: "title",
      key: "title",
      ellipsis: true,
    },
    {
      title: "키워드",
      dataIndex: "keyword",
      key: "keyword",
      render: (keyword: string) => (keyword ? <Tag>{keyword}</Tag> : "-"),
    },
    {
      title: "생성일",
      dataIndex: "created_at",
      key: "created_at",
      render: (date: string) => (date ? new Date(date).toLocaleDateString("ko-KR") : "-"),
    },
    {
      title: "URL",
      dataIndex: "url",
      key: "url",
      render: (url: string) =>
        url ? (
          <a href={url} target="_blank" rel="noopener noreferrer">
            링크
          </a>
        ) : (
          "-"
        ),
    },
  ];

  const portfolioColumns = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
    },
    {
      title: "포트폴리오명",
      dataIndex: "name",
      key: "name",
    },
    {
      title: "사용자",
      key: "user",
      render: (_: any, record: Portfolio) => (
        <div>
          <div>{record.user_name || "-"}</div>
          <Text type="secondary" className="text-xs">
            {record.user_email || "-"}
          </Text>
        </div>
      ),
    },
    {
      title: "생성일",
      dataIndex: "created_at",
      key: "created_at",
      render: (date: string) => (date ? new Date(date).toLocaleDateString("ko-KR") : "-"),
    },
  ];

  const themeColumns = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
    },
    {
      title: "키워드",
      dataIndex: "keyword",
      key: "keyword",
    },
    {
      title: "사용자 수",
      dataIndex: "user_count",
      key: "user_count",
      align: "center" as const,
    },
    {
      title: "주식 수",
      dataIndex: "stock_count",
      key: "stock_count",
      align: "center" as const,
    },
  ];

  const sessionColumns = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
    },
    {
      title: "세션 ID",
      dataIndex: "session_id",
      key: "session_id",
      ellipsis: true,
    },
    {
      title: "사용자",
      key: "user",
      render: (_: any, record: Session) => (
        <div>
          <div>{record.user_name || "-"}</div>
          <Text type="secondary" className="text-xs">
            {record.user_email || "-"}
          </Text>
        </div>
      ),
    },
    {
      title: "만료일",
      dataIndex: "expired_at",
      key: "expired_at",
      render: (date: string) => (date ? new Date(date).toLocaleString("ko-KR") : "-"),
    },
  ];

  const tabItems = [
    {
      key: "dashboard",
      label: (
        <span>
          <BarChart3 className="inline h-4 w-4 mr-2" />
          대시보드
        </span>
      ),
      children: (
        <div>
          <div className="mb-6 flex justify-between items-center">
            <Title level={3}>시스템 통계</Title>
            <Button onClick={refreshStats}>새로고침</Button>
          </div>

          {loading ? (
            <div className="flex justify-center py-20">
              <Spin size="large" />
            </div>
          ) : stats ? (
            <>
              <Row gutter={[16, 16]} className="mb-6">
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="전체 사용자"
                      value={stats.users.total}
                      prefix={<Users className="h-4 w-4" />}
                      suffix={
                        <Badge
                          count={stats.users.new_today}
                          style={{ backgroundColor: "#52c41a" }}
                        />
                      }
                    />
                    <Text type="secondary" className="text-xs">
                      오늘 가입: {stats.users.new_today}명
                    </Text>
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="활성 세션"
                      value={stats.users.active_sessions}
                      prefix={<Activity className="h-4 w-4" />}
                    />
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="전체 뉴스"
                      value={stats.news.total}
                      prefix={<Newspaper className="h-4 w-4" />}
                      suffix={
                        <Badge
                          count={stats.news.new_today}
                          style={{ backgroundColor: "#52c41a" }}
                        />
                      }
                    />
                    <Text type="secondary" className="text-xs">
                      오늘 추가: {stats.news.new_today}개
                    </Text>
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="전체 포트폴리오"
                      value={stats.portfolios.total}
                      prefix={<FolderKanban className="h-4 w-4" />}
                      suffix={
                        <Badge
                          count={stats.portfolios.new_today}
                          style={{ backgroundColor: "#52c41a" }}
                        />
                      }
                    />
                    <Text type="secondary" className="text-xs">
                      오늘 생성: {stats.portfolios.new_today}개
                    </Text>
                  </Card>
                </Col>
              </Row>

              <Row gutter={[16, 16]}>
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="테마 수"
                      value={stats.themes.total}
                      prefix={<TagIcon className="h-4 w-4" />}
                    />
                    <Text type="secondary" className="text-xs">
                      사용자 관심: {stats.themes.user_interests}개
                    </Text>
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="자산 수"
                      value={stats.assets.total}
                      prefix={<TrendingUp className="h-4 w-4" />}
                    />
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="Redis 키"
                      value={stats.redis.keys}
                      prefix={<Database className="h-4 w-4" />}
                    />
                  </Card>
                </Col>
              </Row>
            </>
          ) : null}
        </div>
      ),
    },
    {
      key: "users",
      label: (
        <span>
          <Users className="inline h-4 w-4 mr-2" />
          사용자 관리
        </span>
      ),
      children: (
        <div>
          <Title level={3} className="mb-4">
            사용자 목록 ({usersTotal})
          </Title>
          <Table
            columns={userColumns}
            dataSource={users}
            loading={usersLoading}
            rowKey="id"
            pagination={{
              total: usersTotal,
              pageSize: 50,
              showSizeChanger: true,
              showTotal: (total) => `총 ${total}명`,
            }}
          />
        </div>
      ),
    },
    {
      key: "news",
      label: (
        <span>
          <Newspaper className="inline h-4 w-4 mr-2" />
          뉴스 관리
        </span>
      ),
      children: (
        <div>
          <Title level={3} className="mb-4">
            뉴스 목록 ({newsTotal})
          </Title>
          <Table
            columns={newsColumns}
            dataSource={news}
            loading={newsLoading}
            rowKey="id"
            pagination={{
              total: newsTotal,
              pageSize: 50,
              showSizeChanger: true,
              showTotal: (total) => `총 ${total}개`,
            }}
          />
        </div>
      ),
    },
    {
      key: "portfolios",
      label: (
        <span>
          <FolderKanban className="inline h-4 w-4 mr-2" />
          포트폴리오 관리
        </span>
      ),
      children: (
        <div>
          <Title level={3} className="mb-4">
            포트폴리오 목록 ({portfoliosTotal})
          </Title>
          <Table
            columns={portfolioColumns}
            dataSource={portfolios}
            loading={portfoliosLoading}
            rowKey="id"
            pagination={{
              total: portfoliosTotal,
              pageSize: 50,
              showSizeChanger: true,
              showTotal: (total) => `총 ${total}개`,
            }}
          />
        </div>
      ),
    },
    {
      key: "themes",
      label: (
        <span>
          <TagIcon className="inline h-4 w-4 mr-2" />
          테마 관리
        </span>
      ),
      children: (
        <div>
          <Title level={3} className="mb-4">
            테마 목록 ({themes.length})
          </Title>
          <Table
            columns={themeColumns}
            dataSource={themes}
            loading={themesLoading}
            rowKey="id"
            pagination={false}
          />
        </div>
      ),
    },
    {
      key: "sessions",
      label: (
        <span>
          <Activity className="inline h-4 w-4 mr-2" />
          세션 관리
        </span>
      ),
      children: (
        <div>
          <Title level={3} className="mb-4">
            활성 세션 목록 ({sessionsTotal})
          </Title>
          <Table
            columns={sessionColumns}
            dataSource={sessions}
            loading={sessionsLoading}
            rowKey="id"
            pagination={{
              total: sessionsTotal,
              pageSize: 100,
              showSizeChanger: true,
              showTotal: (total) => `총 ${total}개`,
            }}
          />
        </div>
      ),
    },
    {
      key: "lstm",
      label: (
        <span>
          <Brain className="inline h-4 w-4 mr-2" />
          LSTM 설정
        </span>
      ),
      children: (
        <div>
          <div className="mb-4 flex justify-between items-center">
            <Title level={3}>LSTM 예측 모델 파라미터</Title>
            <Space>
              <Button onClick={handleResetLSTMParams} disabled={lstmParamsSaving}>
                기본값으로 리셋
              </Button>
              <Button 
                type="primary" 
                onClick={handleSaveLSTMParams} 
                loading={lstmParamsSaving}
                disabled={!lstmParams}
              >
                저장
              </Button>
            </Space>
          </div>

          {lstmParamsLoading ? (
            <div className="flex justify-center py-20">
              <Spin size="large" />
            </div>
          ) : lstmParams ? (
            <Card>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <Text strong className="block mb-2">히든 유닛 수 (hidden_size)</Text>
                  <input
                    type="number"
                    min="16"
                    max="256"
                    step="16"
                    value={lstmParams.hidden_size}
                    onChange={(e) => setLstmParams({ ...lstmParams, hidden_size: parseInt(e.target.value) || 64 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    LSTM 레이어의 히든 유닛 수 (16-256, 권장: 32-128)
                  </Text>
                </div>

                <div>
                  <Text strong className="block mb-2">레이어 수 (num_layers)</Text>
                  <input
                    type="number"
                    min="1"
                    max="4"
                    value={lstmParams.num_layers}
                    onChange={(e) => setLstmParams({ ...lstmParams, num_layers: parseInt(e.target.value) || 2 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    LSTM 레이어의 개수 (1-4, 권장: 2)
                  </Text>
                </div>

                <div>
                  <Text strong className="block mb-2">Lookback 기간 (lookback)</Text>
                  <input
                    type="number"
                    min="30"
                    max="180"
                    step="10"
                    value={lstmParams.lookback}
                    onChange={(e) => setLstmParams({ ...lstmParams, lookback: parseInt(e.target.value) || 60 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    예측에 사용할 과거 데이터 일수 (30-180, 권장: 60)
                  </Text>
                </div>

                <div>
                  <Text strong className="block mb-2">학습률 (learning_rate)</Text>
                  <input
                    type="number"
                    min="0.0001"
                    max="0.01"
                    step="0.0001"
                    value={lstmParams.learning_rate}
                    onChange={(e) => setLstmParams({ ...lstmParams, learning_rate: parseFloat(e.target.value) || 0.001 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    모델 학습률 (0.0001-0.01, 권장: 0.001)
                  </Text>
                </div>

                <div>
                  <Text strong className="block mb-2">에포크 수 (epochs)</Text>
                  <input
                    type="number"
                    min="10"
                    max="100"
                    step="5"
                    value={lstmParams.epochs}
                    onChange={(e) => setLstmParams({ ...lstmParams, epochs: parseInt(e.target.value) || 20 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    모델 학습 반복 횟수 (10-100, 권장: 20)
                  </Text>
                </div>

                <div>
                  <Text strong className="block mb-2">배치 크기 (batch_size)</Text>
                  <input
                    type="number"
                    min="16"
                    max="128"
                    step="16"
                    value={lstmParams.batch_size}
                    onChange={(e) => setLstmParams({ ...lstmParams, batch_size: parseInt(e.target.value) || 32 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    한 번에 학습할 데이터 개수 (16-128, 권장: 32)
                  </Text>
                </div>

                <div>
                  <Text strong className="block mb-2">드롭아웃 (dropout)</Text>
                  <input
                    type="number"
                    min="0"
                    max="0.5"
                    step="0.1"
                    value={lstmParams.dropout}
                    onChange={(e) => setLstmParams({ ...lstmParams, dropout: parseFloat(e.target.value) || 0.2 })}
                    className="w-full px-3 py-2 border rounded"
                  />
                  <Text type="secondary" className="text-xs mt-1">
                    과적합 방지를 위한 드롭아웃 비율 (0-0.5, 권장: 0.2)
                  </Text>
                </div>
              </div>
            </Card>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="w-full max-w-7xl mx-auto px-6 py-8">
      <div className="mb-8">
        <Title level={2} className="mb-2">
          관리자 페이지
        </Title>
        <Text type="secondary">
          시스템 관리 및 모니터링을 위한 관리자 대시보드입니다.
        </Text>
      </div>

      <Card>
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={tabItems}
          size="large"
        />
      </Card>
    </div>
  );
};

export default AdminPage;
