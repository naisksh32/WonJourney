import { useState, useEffect, useMemo } from "react";
import { Card, Tabs, Table, Select, Badge, Skeleton, List, Empty, Tag, Divider } from "antd";
import { FsVisualizationData, FinancialStatementUnit } from "../types/fs";
import { isFinancialSector } from "../utils";
import { searchNewsByKeyword } from "@/features/news/api/newsApi";
import type { NewsArticle } from "@/features/news/types/news";
import apiClient from "@/lib/apiClient";

// --- 차트 컴포넌트 임포트 ---
import { QuarterlyChart } from './charts/QuarterlyChart';
import { RevenueRatioChart } from './charts/RevenueRatioChart';
import { IcrChart } from './charts/IcrChart';
import { NetIncomeChart } from './charts/NetIncomeChart';
import { GrowthChart } from './charts/GrowthChart';
import { StabilityChart } from './charts/StabilityChart';
import { CashFlowTTMChart } from './charts/CashFlowTTMChart';
import { AssetCompositionChart } from './charts/AssetCompositionChart';
import { EquityCompositionChart } from './charts/EquityCompositionChart';
import { LiabilitiesCompositionChart } from './charts/LiabilitiesCompositionChart';

// Props 타입 정의 (필요 시 수정하세요)
interface FsDetailViewProps {
  dartNo?: string;
}

// 테이블 데이터 가공 로직
const processStatementsForTable = (statements: FinancialStatementUnit[]) => {
  return statements.map((s, index, arr) => {
    const prev = arr[index - 1];
    return {
      ...s,
      debtToEquity: s.equity ? (s.liabilities / s.equity) * 100 : null,
      profitMargin: s.sales ? (s.profit / s.sales) * 100 : null,
      roa: s.assets ? (s.profit / s.assets) * 100 : null,
      salesGrowth: prev && prev.sales && prev.sales !== 0 ? ((s.sales - prev.sales) / prev.sales) * 100 : null,
      profitGrowth: prev && prev.profit && prev.profit !== 0 ? ((s.profit - prev.profit) / prev.profit) * 100 : null,
    };
  });
};

export function FsDetailView({ dartNo }: FsDetailViewProps) {
  const [data, setData] = useState<FsVisualizationData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  
  // [추가] 선택된 연도를 저장할 State (기본값: 'ALL')
  const [selectedYear, setSelectedYear] = useState<string>("ALL");
  
  // 뉴스 관련 상태
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [isLoadingNews, setIsLoadingNews] = useState(false);
  
  // 테마 관련 상태
  const [themes, setThemes] = useState<Array<{ keyword: string }>>([]);
  const [isLoadingThemes, setIsLoadingThemes] = useState(false);

  useEffect(() => {
    if (!dartNo) {
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    async function fetchFsData() {
      try {
        const res = await fetch(`http://localhost:8000/api/v1/fs/${dartNo}`);
        
        if (res.ok) {
          const responseData = await res.json();
          setData(responseData.data || responseData); 
        } else {
          console.warn(`데이터 로드 실패: ${res.status}`);
          setData(null);
        }
      } catch (error) {
        console.error("재무제표 데이터 로드 중 오류 발생", error);
        setData(null);
      } finally {
        setIsLoading(false);
      }
    }
    fetchFsData();
  }, [dartNo]);

  // 뉴스 데이터 가져오기 (재사용 가능하도록)
  const fetchNews = async () => {
    if (!data?.name) {
      console.warn("[FsDetailView] 뉴스 조회 스킵: data.name이 없습니다.", { data });
      setNews([]);
      return;
    }
    
    try {
      setIsLoadingNews(true);
      console.log("[FsDetailView] 뉴스 조회 시작:", { 
        companyName: data.name,
        companyCode: data.code,
        dartNo: data.dart_no
      });
      
      const response = await searchNewsByKeyword(data.name, 10);
      
      console.log("[FsDetailView] 뉴스 조회 응답 전체:", response);
      console.log("[FsDetailView] 뉴스 조회 응답 상세:", { 
        status: response?.status, 
        hasData: !!response?.data,
        dataKeys: response?.data ? Object.keys(response.data) : [],
        newsCount: response?.data?.news?.length || 0,
        total: response?.data?.total || 0,
        newsSample: response?.data?.news?.slice(0, 2) || []
      });
      
      const newsList = response?.data?.news || [];
      console.log("[FsDetailView] 설정할 뉴스 목록:", newsList.length, "개");
      setNews(newsList);
      
      if (newsList.length === 0) {
        console.warn("[FsDetailView] ⚠️ 뉴스 조회 결과가 비어있습니다.", { 
          companyName: data.name,
          response: response,
          responseString: JSON.stringify(response, null, 2)
        });
      } else {
        console.log("[FsDetailView] ✅ 뉴스 조회 성공:", newsList.length, "개");
      }
    } catch (error: any) {
      console.error("[FsDetailView] ❌ 뉴스 조회 실패:", {
        error,
        message: error?.message,
        response: error?.response,
        status: error?.response?.status,
        data: error?.response?.data,
        companyName: data?.name
      });
      setNews([]);
    } finally {
      setIsLoadingNews(false);
    }
  };
  
  // 테마 데이터 가져오기 (재사용 가능하도록)
  const fetchThemes = async () => {
    if (!data?.name && !data?.code) return;
    
    try {
      setIsLoadingThemes(true);
      const params: { company_name?: string; asset_code?: string } = {};
      // asset_code를 우선 사용 (더 정확한 매칭)
      if (data.code) {
        params.asset_code = data.code;
        console.log("[FsDetailView] 테마 조회: asset_code 사용", data.code);
      } else if (data.name) {
        params.company_name = data.name;
        console.log("[FsDetailView] 테마 조회: company_name 사용", data.name);
      }
      
      console.log("[FsDetailView] 테마 조회 API 호출:", params);
      const response = await apiClient.get<{ status: string; data: { themes: Array<{ keyword: string }>; total: number } }>(
        `/v1/fs/themes`,
        { params }
      );
      const themesList = response.data.data?.themes || [];
      console.log("[FsDetailView] 테마 조회 결과:", themesList);
      setThemes(themesList);
    } catch (error) {
      console.error("[FsDetailView] 테마 조회 실패:", error);
      setThemes([]);
    } finally {
      setIsLoadingThemes(false);
    }
  };
  
  // 재무제표 데이터가 로드되면 뉴스와 테마도 자동으로 가져오기
  useEffect(() => {
    if (data?.name) {
      // data.name이 변경될 때마다 뉴스와 테마를 새로 가져오기
      fetchNews();
      fetchThemes();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data?.name]); // data.name이 변경될 때마다 실행
  
  // 탭 변경 핸들러 (이제는 단순히 탭만 변경)
  const handleTabChange = (activeKey: string) => {
    // 탭 변경만 처리, 데이터는 이미 로드되어 있음
  };

  // 테이블용 전체 데이터 가공
  const statementsForTable = useMemo(() => {
    if (!data?.statements) return [];
    return processStatementsForTable(data.statements);
  }, [data]);

  // [추가] 데이터에서 '연도' 목록 추출 (예: 2016, 2017...)
  const availableYears = useMemo(() => {
    if (!statementsForTable.length) return [];
    // period가 "2016.Q1" 형태라고 가정하고 앞 4자리만 추출 후 중복 제거
    const years = new Set(statementsForTable.map(s => s.period.substring(0, 4)));
    return Array.from(years).sort(); // 오름차순 정렬
  }, [statementsForTable]);

  // [추가] 선택된 연도에 따라 데이터 필터링
  const filteredStatements = useMemo(() => {
    if (selectedYear === "ALL") return statementsForTable;
    return statementsForTable.filter(s => s.period.startsWith(selectedYear));
  }, [statementsForTable, selectedYear]);

  const visualizations = data?.visualizations;

  const isFinancialIndustry = useMemo(() => {
    if (!data) return false;
    return isFinancialSector(data.industry, data.name);
  }, [data]);

  // 테이블 컬럼 정의
  const tableColumns = useMemo(() => {
    const baseColumns = [
      {
        title: '항목',
        dataIndex: 'label',
        key: 'label',
        fixed: 'left' as const,
        width: 150,
        className: 'font-medium',
      },
    ];

    const periodColumns = filteredStatements.map((s) => ({
      title: s.period,
      dataIndex: s.period,
      key: s.period,
      align: 'right' as const,
      width: 120,
    }));

    return [...baseColumns, ...periodColumns];
  }, [filteredStatements]);

  // 테이블 데이터 생성
  const tableData = useMemo(() => {
    const rows = [
      { key: 'sales', label: '매출액' },
      { key: 'profit', label: '순이익' },
      { key: 'assets', label: '총자산' },
      { key: 'liabilities', label: '총부채' },
      { key: 'equity', label: '총자본' },
      { key: 'roe', label: 'ROE' },
    ];

    return rows.map((row) => {
      const data: any = { key: row.key, label: row.label };
      filteredStatements.forEach((s) => {
        const value = (s as any)[row.key];
        data[s.period] =
          value !== null
            ? value.toLocaleString('ko-KR', { maximumFractionDigits: row.key === 'roe' ? 2 : 0 }) +
              (row.key === 'roe' && value !== null ? '%' : '')
            : '-';
      });
      return data;
    });
  }, [filteredStatements]);

  // 로딩 중 화면
  if (isLoading) {
    return (
      <Card className="p-8 w-full h-[600px]">
        <h3 className="mb-6 text-2xl font-bold">재무제표 분석</h3>
        <Skeleton active paragraph={{ rows: 8 }} />
      </Card>
    );
  }

  // 데이터가 아예 없는 경우
  if (!data) {
    return (
      <Card className="p-8 w-full flex items-center justify-center h-[400px]">
        <div className="text-center text-gray-500">
            <p className="text-lg font-medium mb-1">데이터를 찾을 수 없습니다.</p>
            <p className="text-sm">금융업은 일반 기업과 재무제표 회계 기준이 달라 현재 상세 분석 차트를 제공하지 않고 있습니다.</p>
        </div>
      </Card>
    );
  }

  return (
    <Card className="p-8 w-full">
      {/* 상단 헤더 영역 */}
      <div className="flex justify-between items-center mb-6">
        <h3 className="text-2xl font-bold text-foreground">
          {data.name} 재무 분석
        </h3>
        {!isLoadingThemes && themes.length > 0 && (
          <div className="flex flex-wrap gap-2 justify-end">
            {themes.map((theme, index) => (
              <Tag key={index} color="blue" className="text-sm py-1 px-3">
                {theme.keyword}
              </Tag>
            ))}
          </div>
        )}
      </div>
      <hr className="mb-6" />

      {/* 금융업 여부에 따른 분기 처리 */}
      {isFinancialIndustry ? (
        <div className="p-4 bg-muted text-center rounded-md">
           <p>금융업종({data.industry})은 현재 상세 분석을 지원하지 않습니다.</p>
        </div>
      ) : (
        <Tabs defaultActiveKey="chart" className="w-full" onChange={handleTabChange}>
          {/* 추이 시각화 탭 */}
          <Tabs.TabPane tab="추이 시각화" key="chart">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {visualizations && (
                <>
                  {visualizations.quarterly && <QuarterlyChart data={visualizations.quarterly} />}
                  {visualizations.revenue_ratio && <RevenueRatioChart data={visualizations.revenue_ratio} />}
                  {visualizations.icr && <IcrChart data={visualizations.icr} />}
                  {visualizations.net_income && <NetIncomeChart data={visualizations.net_income} />}
                  {visualizations.growth && <GrowthChart data={visualizations.growth} />}
                  {visualizations.stability && <StabilityChart data={visualizations.stability} />}
                  {visualizations.cash_flow_ttm && <CashFlowTTMChart data={visualizations.cash_flow_ttm} />}
                  
                  {visualizations.asset_composition && <AssetCompositionChart data={visualizations.asset_composition} />}
                  {visualizations.equity_composition && <EquityCompositionChart data={visualizations.equity_composition} />}
                  {visualizations.liabilities_composition && <LiabilitiesCompositionChart data={visualizations.liabilities_composition} />}
                </>
              )}
              
              {(!visualizations || Object.keys(visualizations).length === 0) && (
                 <div className="col-span-3 flex flex-col items-center justify-center h-[300px] text-muted-foreground bg-muted rounded-lg border border-dashed border-[var(--border)]">
                    <p>시각화할 차트 데이터가 없습니다.</p>
                    <p className="text-xs mt-1">(데이터 수집이 진행 중이거나 누락되었을 수 있습니다)</p>
                 </div>
              )}
            </div>
          </Tabs.TabPane>

          {/* 테이블 탭 */}
          <Tabs.TabPane tab="상세 재무 테이블" key="table">
            <Card className="p-6">
              {/* 테이블 헤더와 필터 컨트롤 */}
              <div className="flex justify-between items-center mb-4">
                <h4 className="text-lg font-semibold">재무 상태 요약</h4>
                
                {/* 연도 선택 드롭다운 */}
                <div className="w-[120px]">
                  <Select value={selectedYear} onChange={setSelectedYear} style={{ width: '100%' }}>
                    <Select.Option value="ALL">전체 보기</Select.Option>
                    {availableYears.map((year) => (
                      <Select.Option key={year} value={year}>
                        {year}년
                      </Select.Option>
                    ))}
                  </Select>
                </div>
              </div>

              <div className="overflow-x-auto">
                <Table
                  columns={tableColumns}
                  dataSource={tableData}
                  pagination={false}
                  scroll={{ x: 'max-content' }}
                />
              </div>
            </Card>
          </Tabs.TabPane>

          {/* 관련 뉴스 탭 - 마지막으로 이동 */}
          <Tabs.TabPane tab="관련 뉴스" key="news">
            <div className="space-y-6">
              {/* 뉴스 섹션 */}
              <Card className="p-6">
                <h4 className="text-lg font-semibold mb-4">
                  {data?.name ? `${data.name} 관련 뉴스` : "관련 뉴스"}
                </h4>
                
                {/* 디버깅 정보 (개발 환경에서만) */}
                {process.env.NODE_ENV === 'development' && (
                  <div className="mb-4 p-2 bg-gray-100 rounded text-xs">
                    <div>로딩 중: {isLoadingNews ? "예" : "아니오"}</div>
                    <div>뉴스 개수: {news.length}</div>
                    <div>기업명: {data?.name || "없음"}</div>
                  </div>
                )}
                
                {isLoadingNews ? (
                  <Skeleton active paragraph={{ rows: 5 }} />
                ) : news.length === 0 ? (
                  <Empty 
                    description={
                      <div>
                        <p className="mb-2">관련 뉴스가 없습니다.</p>
                        {data?.name && (
                          <p className="text-xs text-gray-400">
                            "{data.name}"에 대한 뉴스를 찾을 수 없습니다.
                          </p>
                        )}
                      </div>
                    }
                  />
                ) : (
                  <List
                    itemLayout="vertical"
                    dataSource={news}
                    renderItem={(item) => (
                      <List.Item
                        key={item.id}
                        className="border-b border-gray-200 last:border-b-0"
                      >
                        <List.Item.Meta
                          title={
                            <a
                              href={item.url || "#"}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-[var(--wj-blue)] hover:underline"
                            >
                              {item.title || "제목 없음"}
                            </a>
                          }
                          description={
                            <div className="space-y-2">
                              {item.summary && (
                                <p className="text-gray-600 text-sm">{item.summary}</p>
                              )}
                              <div className="flex items-center gap-4 text-xs text-gray-400 flex-wrap">
                                {item.created_at && (
                                  <span>{new Date(item.created_at).toLocaleDateString("ko-KR")}</span>
                                )}
                                {item.sentiment && data?.name && item.sentiment[data.name] && (
                                  <span
                                    className={`px-2 py-1 rounded text-xs font-medium ${
                                      item.sentiment[data.name] === "긍정"
                                        ? "bg-status-success text-[var(--status-success)] border border-[var(--status-success)]/30"
                                        : item.sentiment[data.name] === "부정"
                                        ? "bg-status-danger text-[var(--status-danger)] border border-[var(--status-danger)]/30"
                                        : "bg-muted text-muted-foreground border border-[var(--border)]"
                                    }`}
                                  >
                                    {item.sentiment[data.name] === "긍정"
                                      ? "호재"
                                      : item.sentiment[data.name] === "부정"
                                      ? "악재"
                                      : "중립"}
                                  </span>
                                )}
                              </div>
                            </div>
                          }
                        />
                      </List.Item>
                    )}
                  />
                )}
              </Card>
            </div>
          </Tabs.TabPane>
        </Tabs>
      )}
    </Card>
  );
}

// FsDetailView.tsx 파일의 가장 마지막 줄에 추가
export { FsDetailView as FsDetailPage };