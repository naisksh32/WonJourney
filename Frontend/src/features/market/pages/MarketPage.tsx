import React, { useEffect, useState, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import * as d3 from "d3";
import apiClient from "@/lib/apiClient";

interface HeatmapData {
  symbol: string;
  name: string;
  sector: string;
  market_cap: number;
  change_rate: number;
  price: number;
  history: number[];
}

const MarketPage: React.FC = () => {
  const navigate = useNavigate();
  const [heatmapData, setHeatmapData] = useState<HeatmapData[] | null>(null);
  const [hoveredStock, setHoveredStock] = useState<HeatmapData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [loadingProgress, setLoadingProgress] = useState<{ current: number; total: number } | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [marketClosed, setMarketClosed] = useState<boolean>(false);

  const formatMarketCap = (cap: number): string => {
    if (cap >= 1e12) return (cap / 1e12).toFixed(1) + "조 원";
    if (cap >= 1e8) return (cap / 1e8).toFixed(0) + "억 원";
    return cap.toLocaleString() + " 원";
  };

  // 5분 단위로 시간 반올림 (예: 15:02 -> 15:00, 15:07 -> 15:05)
  const roundTo5Minutes = (date: Date): Date => {
    const rounded = new Date(date);
    const minutes = rounded.getMinutes();
    const roundedMinutes = Math.floor(minutes / 5) * 5;
    rounded.setMinutes(roundedMinutes, 0, 0);
    return rounded;
  };

  const svgRef = useRef<SVGSVGElement | null>(null);
  const chartGroupRef = useRef<SVGGElement | null>(null);
  const chartContainerRef = useRef<HTMLDivElement | null>(null);
  const currentZoomK = useRef<number>(1);
  const savedTransform = useRef<d3.ZoomTransform | null>(null);
  const savedHoveredSymbol = useRef<string | null>(null);
  const isInitialRender = useRef<boolean>(true);

  // CSS 변수에서 색상 가져오기 (globals.css의 --market-positive, --market-negative 사용)
  const getCSSVariable = (varName: string): string => {
    if (typeof window !== 'undefined') {
      return getComputedStyle(document.documentElement).getPropertyValue(varName).trim() || varName;
    }
    return varName;
  };

  const POSITIVE = getCSSVariable('--market-positive') || "#04974bff";
  const NEGATIVE = getCSSVariable('--market-negative') || "#c8080fff";
  const NEUTRAL = getCSSVariable('--market-neutral') || "#cececeff";

  const colorScale = d3
    .scaleLinear<string>()
    .domain([-3, 0, 3])
    .range([NEGATIVE, NEUTRAL, POSITIVE])
    .clamp(true);

  // ------------------------------
  // 가로세로 비율 + 면적 기반 텍스트 사이즈 계산
  // ------------------------------
  const calcFontSize = (d: any) => {
    const w = d.x1 - d.x0;
    const h = d.y1 - d.y0;
    const ratio = w / h; // 가로/세로 비율
    const area = w * h; // 면적
    
    let size;
    if (ratio > 2.5) {
      // 매우 가로로 긴 경우
      size = Math.min(h * 0.5, w * 0.08);
    } else if (ratio > 1.5) {
      // 가로로 긴 경우
      size = Math.min(h * 0.4, w * 0.12);
    } else if (ratio > 0.7) {
      // 거의 정사각형
      size = Math.min(w * 0.18, h * 0.32);
    } else if (ratio > 0.4) {
      // 세로로 긴 경우
      size = Math.min(w * 0.25, h * 0.15);
    } else {
      // 매우 세로로 긴 경우
      size = Math.min(w * 0.35, h * 0.1);
    }
    
    // 면적이 큰 경우 폰트 크기 추가 증가
    if (area > 50000) {
      size = size * 1.5; // 큰 박스는 50% 더 크게
    } else if (area > 30000) {
      size = size * 1.3; // 중대형 박스는 30% 더 크게
    }
    
    // 최소 6px, 최대 28px
    return Math.max(6, Math.min(size, 28));
  };

  const TEXT_PADDING = 4;

  const updateTextVisibility = useCallback((k: number) => {
    if (!chartGroupRef.current) return;

    const widthThreshold = 30;
    const heightThreshold = 15;

    d3.select(chartGroupRef.current)
      .selectAll(".stock-text-group")
      .each(function (d: any) {
        const width = (d.x1 - d.x0) * k;
        const height = (d.y1 - d.y0) * k;

        const visible = width > widthThreshold && height > heightThreshold;
        d3.select(this).style("display", visible ? "block" : "none");
        
        // 줌 레벨에 따라 폰트 크기 조정
        if (visible) {
          const textGroup = d3.select(this);
          const nameElement = textGroup.select<SVGTextElement>("text.stock-name").node(); // 기업명
          const percentElement = textGroup.select<SVGTextElement>("text.stock-percent").node(); // 등락률
          
          if (nameElement && percentElement) {
            // 줌 인(확대)하면 폰트 크기 감소, 줌 아웃하면 증가
            const baseFontSize = calcFontSize(d);
            const zoomFactor = Math.pow(k, -0.7); // k가 클수록 작아짐
            const adjustedFontSize = baseFontSize * Math.max(0.6, Math.min(1.2, zoomFactor));
            
            nameElement.setAttribute("font-size", adjustedFontSize.toString());
            percentElement.setAttribute("font-size", (adjustedFontSize * 0.7).toString());
            
            // 텍스트 재계산 (줌 레벨에 맞게)
            const availableWidth = width - TEXT_PADDING * 4;
            let text = d.data.name;
            nameElement.textContent = text;
            let textWidth = nameElement.getComputedTextLength();
            
            if (textWidth > availableWidth && text.length > 1) {
              while (textWidth > availableWidth && text.length > 1) {
                text = text.slice(0, -1);
                nameElement.textContent = text + "…";
                textWidth = nameElement.getComputedTextLength();
              }
            }
          } else if (nameElement) {
            // 등락률 텍스트가 없을 때도 기업명만 조정
            const baseFontSize = calcFontSize(d);
            const zoomFactor = Math.pow(k, -0.7);
            const adjustedFontSize = baseFontSize * Math.max(0.6, Math.min(1.2, zoomFactor));
            nameElement.setAttribute("font-size", adjustedFontSize.toString());
            
            // 텍스트 재계산
            const availableWidth = width - TEXT_PADDING * 4;
            let text = d.data.name;
            nameElement.textContent = text;
            let textWidth = nameElement.getComputedTextLength();
            
            if (textWidth > availableWidth && text.length > 1) {
              while (textWidth > availableWidth && text.length > 1) {
                text = text.slice(0, -1);
                nameElement.textContent = text + "…";
                textWidth = nameElement.getComputedTextLength();
              }
            }
          }
        }
      });
  }, []);

  // ------------------------------
  // 데이터 로딩 (5분마다 자동 갱신) + SSE를 사용한 실시간 진행률
  // ------------------------------
  const eventSourceRef = useRef<EventSource | null>(null);
  const fetchDataRef = useRef<((showRefreshing?: boolean) => Promise<void>) | null>(null);

  // SSE를 사용한 실시간 진행률 수신
  const setupProgressStream = useCallback(() => {
    // 기존 연결이 있으면 종료
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    try {
      const eventSource = new EventSource("http://localhost:8000/api/v1/heatmap/heatmap/progress/stream");
      eventSourceRef.current = eventSource;

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === "progress") {
            const progressPercent = data.total > 0 
              ? ((data.current / data.total) * 100).toFixed(1) 
              : "0.0";
            
            console.log(`[SSE 진행률 업데이트] ${data.current}/${data.total} (${progressPercent}%) | 로딩중: ${data.is_loading}`);
            
            setLoadingProgress({
              current: data.current || 0,
              total: data.total || 0,
            });

            // 진행률이 100%가 되면 자동으로 데이터 가져오기
            if (data.total > 0 && data.current >= data.total) {
              console.log(`[SSE] 진행률 100% 도달 - 자동 데이터 갱신 시작`);
              if (fetchDataRef.current) {
                fetchDataRef.current(false);
              }
            }

            // 로딩이 완료되면 자동으로 데이터 가져오기
            if (!data.is_loading && fetchDataRef.current) {
              console.log(`[SSE] 로딩 완료 - 자동 데이터 갱신 시작`);
              fetchDataRef.current(false);
            }
          }
        } catch (err) {
          console.error("[SSE] 메시지 파싱 오류:", err);
        }
      };

      eventSource.onerror = (error) => {
        console.error("SSE 연결 오류:", error);
        // 연결이 끊어지면 재연결 시도 (백오프 적용)
        setTimeout(() => {
          if (eventSourceRef.current?.readyState === EventSource.CLOSED) {
            setupProgressStream();
          }
        }, 5000);
      };
    } catch (err) {
      console.error("SSE 설정 오류:", err);
      // SSE를 지원하지 않는 경우 폴링으로 폴백
      const fallbackInterval = setInterval(async () => {
        try {
          const res = await fetch("http://localhost:8000/api/v1/heatmap/heatmap/progress");
          if (res.ok) {
            const progressData = await res.json();
            if (progressData.is_loading) {
              setLoadingProgress(progressData.progress);
              if (progressData.progress && progressData.progress.current >= progressData.progress.total) {
                clearInterval(fallbackInterval);
                if (fetchDataRef.current) {
                  fetchDataRef.current(false);
                }
              }
            } else {
              setLoadingProgress(null);
              clearInterval(fallbackInterval);
              if (fetchDataRef.current) {
                fetchDataRef.current(false);
              }
            }
          }
        } catch (fetchErr) {
          console.error("Progress fetch error:", fetchErr);
        }
      }, 1000);
    }
  }, []);

  const fetchData = useCallback(async (showRefreshing = false) => {
    const fetchStartTime = Date.now();
    const timestamp = new Date().toISOString();
    
    try {
      console.log(`[히트맵 업데이트 시작] ${timestamp} | showRefreshing: ${showRefreshing}`);
      
      // 초기 로딩 시에도 SSE 진행률 스트림 시작
      if (!eventSourceRef.current || eventSourceRef.current.readyState === EventSource.CLOSED) {
        setupProgressStream();
      }

      const res = await apiClient.get("/v1/heatmap/heatmap/api");
      const response = res.data;
      const fetchEndTime = Date.now();
      const fetchDuration = fetchEndTime - fetchStartTime;
      
      // 응답이 객체 형태인지 배열 형태인지 확인 (하위 호환성)
      const rawData = Array.isArray(response) ? response : (response.data || []);
      
      // history 데이터 정규화 (객체 배열이면 숫자 배열로 변환)
      const data: HeatmapData[] = rawData.map((item: any) => {
        let history: number[] = [];
        if (item.history && Array.isArray(item.history)) {
          if (item.history.length > 0 && typeof item.history[0] === 'object') {
            // 객체 배열인 경우 (날짜 정보 포함)
            history = item.history
              .map((h: any) => {
                if (typeof h === 'object') {
                  return h.close_price || h.price || null;
                }
                return typeof h === 'number' && !isNaN(h) && h > 0 ? h : null;
              })
              .filter((val: any): val is number => val !== null && val !== undefined && !isNaN(val) && val > 0);
          } else {
            // 숫자 배열인 경우 - 유효한 숫자만 필터링
            history = item.history
              .map((h: any) => {
                const num = typeof h === 'number' ? h : parseFloat(h);
                return !isNaN(num) && num > 0 ? num : null;
              })
              .filter((val: any): val is number => val !== null && val !== undefined);
          }
        }
        return {
          ...item,
          history: history
        };
      });
      const isMarketClosed = Array.isArray(response) ? false : (response.market_closed || false);
      
      // 업데이트 로그 출력
      const fetchDurationSeconds = (fetchDuration / 1000).toFixed(2);
      console.log(`[히트맵 데이터 수신] ${new Date().toISOString()}`);
      console.log(`  - 종목 수: ${data.length}개`);
      console.log(`  - 장 마감 여부: ${isMarketClosed ? '마감' : '진행중'}`);
      console.log(`  - 응답 시간: ${fetchDuration}ms (${fetchDurationSeconds}초)`);
      
      if (data.length > 0) {
        // 등락률 통계
        const changeRates = data.map(d => d.change_rate);
        const maxChange = Math.max(...changeRates);
        const minChange = Math.min(...changeRates);
        const avgChange = changeRates.reduce((a, b) => a + b, 0) / changeRates.length;
        const positiveCount = changeRates.filter(r => r > 0).length;
        const negativeCount = changeRates.filter(r => r < 0).length;
        const neutralCount = changeRates.filter(r => r === 0).length;
        
        console.log(`  - 등락률 통계:`);
        console.log(`    * 최대: +${maxChange.toFixed(2)}%`);
        console.log(`    * 최소: ${minChange.toFixed(2)}%`);
        console.log(`    * 평균: ${avgChange.toFixed(2)}%`);
        console.log(`    * 상승: ${positiveCount}개, 하락: ${negativeCount}개, 보합: ${neutralCount}개`);
        
        // 시가총액 상위 5개
        const top5ByMarketCap = [...data]
          .sort((a, b) => b.market_cap - a.market_cap)
          .slice(0, 5)
          .map(d => ({ name: d.name, market_cap: d.market_cap, change_rate: d.change_rate }));
        console.log(`  - 시가총액 상위 5개:`);
        top5ByMarketCap.forEach((stock, idx) => {
          const capInTrillion = (stock.market_cap / 1e12).toFixed(1);
          console.log(`    ${idx + 1}. ${stock.name}: ${capInTrillion}조원 (${stock.change_rate > 0 ? '+' : ''}${stock.change_rate.toFixed(2)}%)`);
        });
        
        // 등락률 상위 5개 (상승)
        const top5Rising = [...data]
          .filter(d => d.change_rate > 0)
          .sort((a, b) => b.change_rate - a.change_rate)
          .slice(0, 5)
          .map(d => ({ name: d.name, change_rate: d.change_rate, price: d.price }));
        if (top5Rising.length > 0) {
          console.log(`  - 등락률 상위 5개 (상승):`);
          top5Rising.forEach((stock, idx) => {
            console.log(`    ${idx + 1}. ${stock.name}: +${stock.change_rate.toFixed(2)}% (${stock.price.toLocaleString()}원)`);
          });
        }
        
        // 등락률 하위 5개 (하락)
        const top5Falling = [...data]
          .filter(d => d.change_rate < 0)
          .sort((a, b) => a.change_rate - b.change_rate)
          .slice(0, 5)
          .map(d => ({ name: d.name, change_rate: d.change_rate, price: d.price }));
        if (top5Falling.length > 0) {
          console.log(`  - 등락률 하위 5개 (하락):`);
          top5Falling.forEach((stock, idx) => {
            console.log(`    ${idx + 1}. ${stock.name}: ${stock.change_rate.toFixed(2)}% (${stock.price.toLocaleString()}원)`);
          });
        }
      }
      
      setMarketClosed(isMarketClosed);
      
      // 마지막 업데이트 시간이 있으면 설정 (정규 매매시간 중/종료 후 모두)
      if (!Array.isArray(response) && response.last_updated) {
        const lastUpdatedDate = new Date(response.last_updated);
        setLastUpdated(roundTo5Minutes(lastUpdatedDate));
        console.log(`  - 마지막 업데이트 시간: ${lastUpdatedDate.toLocaleString('ko-KR')}`);
      } else if (!isMarketClosed && data.length > 0) {
        // 정규 매매시간 중이고 데이터가 있으면 현재 시간으로 업데이트 (5분 단위로 반올림)
        const now = roundTo5Minutes(new Date());
        setLastUpdated(now);
        console.log(`  - 마지막 업데이트 시간: ${now.toLocaleString('ko-KR')} (현재 시간)`);
      }
      // 정규 매매시간 종료 후에는 백엔드에서 반환한 last_updated 사용 (위에서 설정한 값)
      
      // 호버된 종목 유지 (데이터 업데이트 시에도)
      if (savedHoveredSymbol.current && data.length > 0) {
        const savedStock = data.find(stock => stock.symbol === savedHoveredSymbol.current);
        if (savedStock) {
          setHoveredStock(savedStock);
        } else {
          // 저장된 종목이 없으면 시가총액이 가장 큰 종목 선택
          const maxCap = data.reduce((a, b) =>
            a.market_cap > b.market_cap ? a : b
          );
          setHoveredStock(maxCap);
          savedHoveredSymbol.current = maxCap.symbol;
        }
      } else if (data.length > 0) {
        // 초기 로드 시에만 시가총액이 가장 큰 종목 선택
        const maxCap = data.reduce((a, b) =>
          a.market_cap > b.market_cap ? a : b
        );
        setHoveredStock(maxCap);
        savedHoveredSymbol.current = maxCap.symbol;
      }
      
      setHeatmapData(data);
      setError(null); // 에러 초기화
      setLoadingProgress(null); // 로딩 완료
      // 업데이트 시간은 위에서 이미 설정됨 (정규 매매시간 종료 후 마지막 시간 유지)

      console.log(`[히트맵 업데이트 완료] ${new Date().toISOString()} | 총 소요 시간: ${fetchDuration}ms\n`);
      
      // SSE 연결은 유지 (다음 로딩을 위해)
    } catch (err: any) {
        // 503 에러 처리 (로딩 중)
        if (err.response?.status === 503) {
          const errorData = err.response.data;
          if (errorData?.detail && errorData.detail.progress) {
            setLoadingProgress(errorData.detail.progress);
            setError("히트맵 구성중입니다...");
            
            const progress = errorData.detail.progress;
            console.log(`[히트맵 로딩 중] 진행률: ${progress.current}/${progress.total} (${((progress.current / progress.total) * 100).toFixed(1)}%)`);

            // 로딩 중일 때 SSE 스트림 시작 (이미 시작되어 있을 수 있음)
            if (!eventSourceRef.current || eventSourceRef.current.readyState === EventSource.CLOSED) {
              setupProgressStream();
            }
            return;
          } else {
            setError("히트맵 구성중입니다... 잠시 후 다시 시도해주세요.");
            console.warn(`[히트맵 로딩 중] 상세 정보 없음`);
            return;
          }
        }
        
        const errorTime = Date.now();
        const errorDuration = errorTime - fetchStartTime;
        console.error(`[히트맵 업데이트 실패] ${new Date().toISOString()} | 소요 시간: ${errorDuration}ms`);
        console.error(`  - 오류 메시지: ${err.message}`);
        console.error(`  - 오류 상세:`, err);
        setError(err.message || "히트맵 데이터를 불러오는데 실패했습니다.");
    } finally {
      setLoading(false);
    }
  }, [setupProgressStream]);

  // fetchData를 ref에 할당하여 fetchProgress에서 호출할 수 있도록 함
  useEffect(() => {
    fetchDataRef.current = fetchData;
  }, [fetchData]);

  // 정규 매매시간 체크 함수 (평일 09:00 ~ 15:30)
  const isMarketOpen = useCallback(() => {
    const now = new Date();
    const day = now.getDay(); // 0=일요일, 6=토요일
    
    // 주말 체크
    if (day === 0 || day === 6) {
      return false;
    }
    
    const hour = now.getHours();
    const minute = now.getMinutes();
    
    // 장 시작 전 (09:00 이전)
    if (hour < 9) {
      return false;
    }
    
    // 장 마감 후 (15:30 이후)
    if (hour > 15 || (hour === 15 && minute >= 30)) {
      return false;
    }
    
    return true;
  }, []);

  useEffect(() => {
    // 초기 로드
    fetchData();

    // 30초마다 자동 갱신 (실시간 현재가 업데이트에 맞춤)
    // 정규 매매시간이 아니면 업데이트하지 않음
    const interval = setInterval(() => {
      if (isMarketOpen()) {
        fetchData(false); // showRefreshing=false로 조용히 갱신
      }
    }, 30 * 1000); // 30초

    return () => {
      clearInterval(interval);
      // SSE 연결 종료
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
    };
  }, [fetchData, isMarketOpen]);

  // ------------------------------
  // Treemap 렌더링
  // ------------------------------
  useEffect(() => {
    if (!heatmapData || !svgRef.current || !chartContainerRef.current) return;

    console.log(`[히트맵 렌더링] Treemap 그리기 시작 - 종목 수: ${heatmapData.length}개`);

    const render = (isUpdate = false) => {
      const renderStartTime = Date.now();
      const width = chartContainerRef.current!.clientWidth;
      const height = chartContainerRef.current!.clientHeight;
      if (!width || !height) return;

      const svg = d3.select(svgRef.current);
      
      // 업데이트가 아닐 때만 전체 제거 (초기 렌더링)
      if (!isUpdate) {
        svg.selectAll("*").remove();
      }
      
      // SVG에 명시적으로 width와 height 설정 (줌 작동을 위해 필요)
      // CSS로 크기가 조정되므로 viewBox도 함께 설정
      if (!isUpdate) {
        svg.attr("width", width)
           .attr("height", height)
           .attr("viewBox", `0 0 ${width} ${height}`)
           .attr("preserveAspectRatio", "none");
      }

      let chartGroup = svg.select<SVGGElement>("g.chart-group");
      if (chartGroup.empty()) {
        chartGroup = svg.append("g").attr("class", "chart-group") as d3.Selection<SVGGElement, unknown, null, undefined>;
        chartGroupRef.current = chartGroup.node()!;
      } else {
        chartGroupRef.current = chartGroup.node()!;
      }

      // 줌은 초기 렌더링 시에만 설정
      if (!isUpdate) {
        const zoom = d3.zoom<SVGSVGElement, unknown>()
          .scaleExtent([0.5, 10])
          .on("zoom", (event) => {
            chartGroup.attr("transform", event.transform);
            currentZoomK.current = event.transform.k;
            savedTransform.current = event.transform; // 줌 transform 저장
            updateTextVisibility(event.transform.k);
          });

        svg.call(zoom as any);
        
        // 저장된 transform이 있으면 복원 (zoom을 설정한 후에 실행)
        if (savedTransform.current) {
          zoom.transform(svg as any, savedTransform.current);
        }
      }

      // ---- 그룹핑 ----
      const grouped = d3.group(heatmapData, d => d.sector);
      const rootNode = {
        name: "Market",
        children: Array.from(grouped, ([sector, stocks]) => ({
          name: sector === "N/A" ? "기타" : sector,
          children: stocks,
        }))
      };

      const root = d3.hierarchy(rootNode)
        .sum((d: any) => d.market_cap)
        .sort((a, b) => (b.value || 0) - (a.value || 0));

      d3.treemap()
        .size([width, height])
        .paddingInner(2)
        .paddingOuter(1)
        .paddingTop(19)(root);

      // 데이터를 symbol로 키링
      const dataMap = new Map(root.leaves().map((d: any) => [d.data.symbol, d]));
      
      // 기존 노드 선택 및 업데이트
      const nodes = chartGroup
        .selectAll<SVGGElement, any>("g.stock")
        .data(root.leaves(), (d: any) => d.data.symbol);
      
      // 새 노드 추가
      const nodesEnter = nodes.enter()
        .append("g")
        .attr("class", "stock");
      
      // 기존 노드와 새 노드 병합
      const nodesMerged = nodesEnter.merge(nodes as any);
      
      // transform 업데이트 (위치는 업데이트)
      nodesMerged.attr("transform", d => `translate(${d.x0},${d.y0})`);
      
      // 제거된 노드 삭제
      nodes.exit().remove();

      // ------------------------------
      // Rect (호버 및 클릭 이벤트를 위해 먼저 추가)
      // ------------------------------
      const rects = nodesEnter.append("rect");
      const rectsUpdate = nodesMerged.select<SVGRectElement>("rect");
      const rectsMerged = rects.merge(rectsUpdate);
      
      // Rect 속성 업데이트 (값만 변경)
      rectsMerged
        .attr("width", d => Math.max(0, d.x1 - d.x0))
        .attr("height", d => Math.max(0, d.y1 - d.y0))
        .style("fill", d => colorScale(d.data.change_rate))
        .style("stroke", "var(--border)")
        .style("stroke-width", 2)
        .style("cursor", "pointer")
        .style("pointer-events", "all");
      
      // 이벤트는 새로 추가된 rect에만 설정 (중복 방지)
      rects
        .on("mouseenter", (event, d) => {
          setHoveredStock(d.data);
          savedHoveredSymbol.current = d.data.symbol; // 호버된 종목 저장
          d3.select(event.currentTarget).style("stroke", "var(--foreground)");
        })
        .on("mouseleave", (event) => {
          d3.select(event.currentTarget).style("stroke", "var(--border)");
        })
        .on("click", (event, d) => {
          event.stopPropagation(); // 줌 이벤트와 충돌 방지
          // 재무제표 페이지로 이동 (종목명을 쿼리 파라미터로 전달)
          navigate(`/app/fs?stock=${encodeURIComponent(d.data.name)}`);
        });
      
      // 기존 rect에도 이벤트 재설정 (데이터 업데이트 시)
      rectsUpdate
        .on("mouseenter", (event, d) => {
          setHoveredStock(d.data);
          savedHoveredSymbol.current = d.data.symbol;
          d3.select(event.currentTarget).style("stroke", "var(--foreground)");
        })
        .on("mouseleave", (event) => {
          d3.select(event.currentTarget).style("stroke", "var(--border)");
        })
        .on("click", (event, d) => {
          event.stopPropagation();
          navigate(`/app/fs?stock=${encodeURIComponent(d.data.name)}`);
        });

      // ------------------------------
      // ClipPath (새 노드에만 추가)
      // ------------------------------
      nodesEnter.append("clipPath")
        .attr("id", d => `clip-${d.data.symbol}`)
        .append("rect")
        .attr("x", TEXT_PADDING)
        .attr("y", TEXT_PADDING)
        .attr("width", d => Math.max(0, (d.x1 - d.x0) - TEXT_PADDING * 2))
        .attr("height", d => Math.max(0, (d.y1 - d.y0) - TEXT_PADDING * 2));
      
      // 기존 clipPath 업데이트
      nodesMerged.select("clipPath rect")
        .attr("width", d => Math.max(0, (d.x1 - d.x0) - TEXT_PADDING * 2))
        .attr("height", d => Math.max(0, (d.y1 - d.y0) - TEXT_PADDING * 2));

      // ------------------------------
      // Text 그룹 (pointer-events: none으로 설정하여 rect 이벤트가 작동하도록)
      // ------------------------------
      const textGroupEnter = nodesEnter.append("g")
        .attr("class", "stock-text-group")
        .style("pointer-events", "none");
      
      const textGroupUpdate = nodesMerged.select<SVGGElement>("g.stock-text-group");
      const textGroupMerged = textGroupEnter.merge(textGroupUpdate);
      
      textGroupMerged
        .style("pointer-events", "none")
        .attr("clip-path", d => `url(#clip-${d.data.symbol})`);

      // 이름 텍스트
      const nameTextEnter = textGroupEnter.append("text")
        .attr("class", "stock-name");
      const nameTextUpdate = textGroupMerged.select<SVGTextElement>("text.stock-name");
      const nameTextMerged = nameTextEnter.merge(nameTextUpdate);
      
      nameTextMerged
        .attr("text-anchor", "middle")
        .style("font-weight", "bold")
        .style("fill", "var(--brand-main-background)")
        .attr("font-size", d => calcFontSize(d))
        .attr("x", d => (d.x1 - d.x0) / 2)
        .attr("y", d => {
          const fs = calcFontSize(d);
          return (d.y1 - d.y0) / 2 - fs * 0.3 + TEXT_PADDING;
        })
        .text(d => d.data.name)
        .each(function(d) {
          const textElement = this as SVGTextElement;
          const availableWidth = d.x1 - d.x0 - TEXT_PADDING * 4;
          
          // 실제 텍스트 너비 측정
          let textWidth = textElement.getComputedTextLength();
          let text = d.data.name;
          
          // 너비가 초과하면 글자를 하나씩 줄이면서 ...을 붙임
          if (textWidth > availableWidth && text.length > 1) {
            while (textWidth > availableWidth && text.length > 1) {
              text = text.slice(0, -1);
              textElement.textContent = text + "…";
              textWidth = textElement.getComputedTextLength();
            }
          }
        });
      
      // 이름 텍스트는 업데이트 시에도 재계산
      nameTextUpdate.each(function(d) {
        const textElement = this as SVGTextElement;
        const availableWidth = d.x1 - d.x0 - TEXT_PADDING * 4;
        
        let textWidth = textElement.getComputedTextLength();
        let text = d.data.name;
        
        if (textWidth > availableWidth && text.length > 1) {
          while (textWidth > availableWidth && text.length > 1) {
            text = text.slice(0, -1);
            textElement.textContent = text + "…";
            textWidth = textElement.getComputedTextLength();
          }
        }
      });

      // % 텍스트 (등락률) - 이름 밑에 표시
      const percentTextEnter = textGroupEnter.append("text")
        .attr("class", "stock-percent");
      const percentTextUpdate = textGroupMerged.select<SVGTextElement>("text.stock-percent");
      const percentTextMerged = percentTextEnter.merge(percentTextUpdate);
      
      percentTextMerged
        .attr("text-anchor", "middle")
        .style("fill", "var(--brand-main-background)")
        .attr("font-size", d => calcFontSize(d) * 0.7)
        .attr("x", d => (d.x1 - d.x0) / 2)
        .attr("y", d => {
          const fs = calcFontSize(d);
          return (d.y1 - d.y0) / 2 + fs * 0.8 + TEXT_PADDING;
        })
        .text(d =>
          `${d.data.change_rate > 0 ? "+" : ""}${d.data.change_rate}%`
        );

      // Sector Title
      const sectorTitles = chartGroup.selectAll<SVGTextElement, any>(".sector-title")
        .data(root.children || [], (d: any) => d.data.name);
      
      sectorTitles.enter()
        .append("text")
        .attr("class", "sector-title")
        .merge(sectorTitles as any)
        .attr("x", d => d.x0 + 4)
        .attr("y", d => d.y0 + 14)
        .style("font-size", 12)
        .style("font-weight", "bold")
        .style("fill", "var(--foreground)")
        .text(d => d.data.name);
      
      sectorTitles.exit().remove();

      // 줌 레벨에 따른 텍스트 가시성 및 크기 조정
      updateTextVisibility(currentZoomK.current);
      
      const renderEndTime = Date.now();
      const renderDuration = renderEndTime - renderStartTime;
      if (isUpdate) {
        console.log(`[히트맵 렌더링] 업데이트 완료 - 소요 시간: ${renderDuration}ms`);
      } else {
        console.log(`[히트맵 렌더링] 초기 렌더링 완료 - 소요 시간: ${renderDuration}ms`);
      }
    };

    // 초기 렌더링인지 확인
    const shouldUpdate = !isInitialRender.current && chartGroupRef.current !== null;
    render(shouldUpdate);
    
    if (isInitialRender.current) {
      isInitialRender.current = false;
    }
    
    // 리사이즈 감지를 위한 ResizeObserver 사용 (사이드바 열림/닫힘 감지)
    const resizeObserver = new ResizeObserver(() => {
      if (chartContainerRef.current) {
        const shouldUpdateNow = !isInitialRender.current && chartGroupRef.current !== null;
        render(shouldUpdateNow);
      }
    });
    
    if (chartContainerRef.current) {
      resizeObserver.observe(chartContainerRef.current);
    }
    
    const handleResize = () => {
      const shouldUpdateNow = !isInitialRender.current && chartGroupRef.current !== null;
      render(shouldUpdateNow);
    };
    
    window.addEventListener("resize", handleResize);
    
    return () => {
      window.removeEventListener("resize", handleResize);
      resizeObserver.disconnect();
    };
  }, [heatmapData, updateTextVisibility]);

  // ------------------------------
  // 스파크라인
  // ------------------------------
  useEffect(() => {
    const wrap = d3.select("#fixed-sparkline-chart");
    wrap.selectAll("*").remove();

    if (!hoveredStock) {
      console.log("[추세선] hoveredStock이 null입니다");
      return;
    }

    if (!hoveredStock.history || hoveredStock.history.length < 2) {
      console.log("[추세선] history 데이터 부족:", {
        symbol: hoveredStock.symbol,
        name: hoveredStock.name,
        historyLength: hoveredStock.history?.length || 0,
        history: hoveredStock.history
      });
      return;
    }

    // 유효한 숫자만 필터링
    const validData = hoveredStock.history
      .filter((val: any) => typeof val === 'number' && !isNaN(val) && val > 0)
      .slice()
      .reverse();
    
    if (validData.length < 2) {
      console.log("[추세선] 유효한 history 데이터 부족:", {
        symbol: hoveredStock.symbol,
        name: hoveredStock.name,
        originalLength: hoveredStock.history.length,
        validLength: validData.length
      });
      return;
    }

    const w = 120;
    const h = 30;

    const svg = wrap.append("svg").attr("width", w).attr("height", h);

    const x = d3.scaleLinear().domain([0, validData.length - 1]).range([0, w]);
    
    // extent 결과 검증
    const extent = d3.extent(validData) as [number, number];
    if (!extent[0] || !extent[1] || isNaN(extent[0]) || isNaN(extent[1]) || extent[0] === extent[1]) {
      console.log("[추세선] 유효하지 않은 extent:", extent);
      return;
    }
    
    const y = d3.scaleLinear()
      .domain(extent)
      .range([h - 2, 2]);

    const line = d3.line<number>()
      .x((_, i) => x(i))
      .y(v => {
        const yVal = y(v);
        return isNaN(yVal) ? 0 : yVal;
      });

    svg.append("path")
      .datum(validData)
      .attr("d", line)
      .style("fill", "none")
      .style("stroke",
        hoveredStock.change_rate > 0
          ? POSITIVE
          : hoveredStock.change_rate < 0
          ? NEGATIVE
          : "var(--muted-foreground)")
      .style("stroke-width", 2);
  }, [hoveredStock]);

  // ------------------------------
  // UI
  // ------------------------------
  const colorLegendData = [-3.0, -2.0, -1.0, 0, 1.5, 3.5, 5.5].map(v => ({
    label: `${v}%`,
    color: colorScale(v)
  }));

  // 초기 로딩 중일 때 블러 오버레이 표시
  const showLoadingOverlay = loading || (error && loadingProgress);

  return (
    <div className="bg-background text-foreground h-full w-full flex flex-col relative min-h-0">
      {/* 블러 오버레이 (초기 로딩 중) */}
      {showLoadingOverlay && (
        <div className="absolute inset-0 bg-background/50 backdrop-blur-sm z-50 flex items-center justify-center">
          <div className="flex flex-col items-center gap-4">
            <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
            <div className="text-lg font-semibold">히트맵 구성중입니다...</div>
            {loadingProgress && (
              <div className="w-64">
                <div className="text-sm text-muted-foreground mb-2 text-center">
                  {loadingProgress.current} / {loadingProgress.total} 종목 로딩 중
                </div>
                <div className="w-full bg-muted rounded-full h-2.5">
                  <div
                    className="bg-[var(--brand-main)] h-2.5 rounded-full transition-all duration-300"
                    style={{ width: `${(loadingProgress.current / loadingProgress.total) * 100}%` }}
                  ></div>
                </div>
                <div className="text-xs text-muted-foreground mt-1 text-center">
                  {Math.round((loadingProgress.current / loadingProgress.total) * 100)}%
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Header */}
      <div className="grid grid-cols-6 items-center px-6 h-16 bg-surface-elevated border-b border-border">

        {/* 1 */}
        <div className="flex flex-col justify-center items-center h-full gap-1">
          <h1 className="text-xl font-bold">코스피 마켓맵</h1>
          {marketClosed ? (
            <div className="text-xs text-[var(--status-danger)] font-semibold">
              {lastUpdated ? (
                <>정규 매매시간 종료 (마지막 업데이트: {lastUpdated.getMonth() + 1}/{lastUpdated.getDate()} {lastUpdated.getHours()}:{String(lastUpdated.getMinutes()).padStart(2, '0')})</>
              ) : (
                "정규 매매시간 종료"
              )}
            </div>
          ) : (
            <div className="text-xs text-market-positive font-semibold">
              실시간 업데이트 중
              <span className="text-muted-foreground ml-1">
                (± 1분 소요)
              </span>
            </div>
          )}
        </div>

        {/* 2 */}
        <div className="flex flex-col justify-center items-center border-l border-border h-full">
          <div className="text-xs mb-1">변동률</div>
          <div className="flex w-full">
            {colorLegendData.map((item, idx) => (
              <div
                key={idx}
                className="h-5 flex justify-center items-center text-[10px] font-bold"
                style={{
                  width: `${100 / colorLegendData.length}%`,
                  backgroundColor: item.color
                }}
              >
                {item.label}
              </div>
            ))}
          </div>
        </div>

        {/* 3 */}
        <div className="flex justify-center items-center border-l border-border h-full">

          {hoveredStock ? (
            <div className="flex flex-col">
              <div className="text-xs text-muted-foreground">
                {hoveredStock.sector}
              </div>
              <div className="text-lg font-bold mt-1">
                {hoveredStock.name}
                <span className="text-xs ml-1 text-muted-foreground">
                  ({hoveredStock.symbol})
                </span>
              </div>
            </div>
          ) : (
            <div className="text-muted-foreground">종목을 선택해주세요</div>
          )}
        </div>

        {/* 4 */}
        <div className="flex justify-center items-center border-l border-border h-full">

          {hoveredStock ? (
            <div className="flex flex-col">
              <div className="text-xs">시가총액</div>
              <div className="text-lg font-bold mt-1">
                {formatMarketCap(hoveredStock.market_cap)}
              </div>
            </div>
          ) : (
            <div className="text-muted-foreground">—</div>
          )}
        </div>

        {/* 5 */}
        <div className="flex justify-center items-center border-l border-border h-full">

          {hoveredStock ? (
            <div className="flex flex-col">
              <div className="text-xs text-muted-foreground">현재가</div>
              <div className="flex items-baseline mt-1 gap-1">
                <div
                  className="text-lg font-bold"
                  style={{
                    color:
                      hoveredStock.change_rate > 0
                        ? POSITIVE
                        : hoveredStock.change_rate < 0
                        ? NEGATIVE
                        : "var(--muted-foreground)",
                  }}
                >
                  {hoveredStock.price.toLocaleString()}원
                </div>
                <div
                  className="text-sm"
                  style={{
                    color:
                      hoveredStock.change_rate > 0
                        ? POSITIVE
                        : hoveredStock.change_rate < 0
                        ? NEGATIVE
                        : "var(--muted-foreground)",
                  }}
                >
                  ({hoveredStock.change_rate > 0 ? "+" : ""}{hoveredStock.change_rate}%)
                </div>
              </div>
            </div>
          ) : (
            <div className="text-muted-foreground">—</div>
          )}
        </div>

        {/* 6 */}
        <div className="flex justify-center items-center border-l border-border h-full">

          <div className="flex flex-col">
            <div className="text-xs text-muted-foreground">
              추세선
            </div>

            <div
              id="fixed-sparkline-chart"
              className="mt-1 flex-shrink-0"
            ></div>
          </div>
        </div>
      </div>

      {/* Treemap */}
      <div
        ref={chartContainerRef}
        className="flex-1 min-h-0 min-w-0 overflow-hidden border-t border-border"
      >
        <svg ref={svgRef} className="w-full h-full"></svg>
      </div>
    </div>
  );
};

export default MarketPage;