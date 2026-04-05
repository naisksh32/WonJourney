import { Card, Progress, Button, Modal, Checkbox, Row, Col, Alert } from "antd";
import {
  LayoutDashboard,
  Newspaper,
  GraduationCap,
  Sparkles,
  Cloud,
  CloudRain,
  Sun,
  CloudSun,
  Star,
  Loader2,
  PlusCircle,
  Link as LinkIcon,
} from "lucide-react";
import { useAuth } from "@/features/auth";
import { MarketOverviewCard } from "@/features/market/components/MarketOverviewCard";
import { getMarketOverview, getMarketOverviewWithChart, MarketOverviewResponse, MarketOverviewWithChartResponse, getWeather, WeatherResponse } from "@/features/market/api/marketApi";
import { getPortfolioList, getPortfolioById, getDefaultPortfolio, getPortfolioValue, createPortfolioFromMyData } from "@/features/portfolio/api/portfolioApi";
import { getLearningProgress } from "@/features/learning/api/learningApi";
import { useNews } from "@/features/news/contexts/NewsContext";
import type { Portfolio } from "@/types/portfolio";
import type { NewsArticle } from "@/features/news/types/news";
import React, { useEffect, useState, useMemo, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { InfiniteMovingCards } from "@/components/ui/infinite-moving-cards";

// 환영 미디어 컴포넌트 (MOV/WebM 동영상 지원 - 투명 배경)
function WelcomeImage() {
  const [hasMedia, setHasMedia] = useState(false);
  const [mediaError, setMediaError] = useState(false);
  const videoRef = React.useRef<HTMLVideoElement>(null);

  React.useEffect(() => {
    if (videoRef.current) {
      const video = videoRef.current;
      
      const handleLoadedMetadata = () => {
        console.log("[WelcomeImage] ✅ 비디오 메타데이터 로드:", {
          videoWidth: video.videoWidth,
          videoHeight: video.videoHeight,
          duration: video.duration,
          currentSrc: video.currentSrc,
        });
      };
      
      const handleCanPlay = () => {
        console.log("[WelcomeImage] ✅ 비디오 재생 가능:", {
          currentSrc: video.currentSrc,
          readyState: video.readyState,
          networkState: video.networkState,
          videoWidth: video.videoWidth,
          videoHeight: video.videoHeight,
        });
        setHasMedia(true);
        setMediaError(false);
      };
      
      const handlePlay = () => {
        console.log("[WelcomeImage] ▶️ 비디오 재생 시작");
      };
      
      const handlePlaying = () => {
        console.log("[WelcomeImage] ▶️ 비디오 재생 중");
      };
      
      const handleError = (e: any) => {
        console.error("[WelcomeImage] ❌ 비디오 로드 실패:", {
          error: e,
          errorCode: video.error?.code,
          errorMessage: video.error?.message,
          networkState: video.networkState,
          readyState: video.readyState,
          currentSrc: video.currentSrc,
          src: video.src,
        });
        setMediaError(true);
        setHasMedia(false);
      };
      
      const handleLoadStart = () => {
        console.log("[WelcomeImage] 비디오 로드 시작");
      };
      
      const handleLoadedData = () => {
        console.log("[WelcomeImage] 비디오 데이터 로드 완료");
      };
      
      video.addEventListener("loadedmetadata", handleLoadedMetadata);
      video.addEventListener("canplay", handleCanPlay);
      video.addEventListener("play", handlePlay);
      video.addEventListener("playing", handlePlaying);
      video.addEventListener("error", handleError);
      video.addEventListener("loadstart", handleLoadStart);
      video.addEventListener("loadeddata", handleLoadedData);
      
      // 비디오 재생 시도
      const playPromise = video.play();
      if (playPromise !== undefined) {
        playPromise.catch((error) => {
          console.error("[WelcomeImage] 비디오 재생 실패:", error);
        });
      }
      
      return () => {
        video.removeEventListener("loadedmetadata", handleLoadedMetadata);
        video.removeEventListener("canplay", handleCanPlay);
        video.removeEventListener("play", handlePlay);
        video.removeEventListener("playing", handlePlaying);
        video.removeEventListener("error", handleError);
        video.removeEventListener("loadstart", handleLoadStart);
        video.removeEventListener("loadeddata", handleLoadedData);
      };
    }
  }, []);

  useEffect(() => {
    if (videoRef.current && hasMedia) {
      const video = videoRef.current;
      console.log("[WelcomeImage] 비디오 렌더링 상태:", {
        videoWidth: video.videoWidth,
        videoHeight: video.videoHeight,
        clientWidth: video.clientWidth,
        clientHeight: video.clientHeight,
        offsetWidth: video.offsetWidth,
        offsetHeight: video.offsetHeight,
        display: window.getComputedStyle(video).display,
        visibility: window.getComputedStyle(video).visibility,
        opacity: window.getComputedStyle(video).opacity,
      });
    }
  }, [hasMedia]);

  return (
    <div className="flex items-center justify-center overflow-visible flex-shrink-0 bg-transparent">
      {!mediaError ? (
        <video
          ref={videoRef}
          autoPlay
          loop
          muted
          playsInline
          preload="auto"
          style={{ 
            width: '180px',
            height: '180px',
            objectFit: 'contain',
            display: 'block',
            backgroundColor: 'transparent',
            pointerEvents: 'none'
          }}
        >
          <source src="/design/wibee.webm" type="video/webm" />
        </video>
      ) : (
        <div className="w-12 h-12 bg-[var(--brand-main)] rounded-xl flex items-center justify-center">
          <Sparkles className="h-6 w-6 text-[var(--brand-main-foreground)]" />
        </div>
      )}
    </div>
  );
}

// 시간대별 환영 메시지 생성 함수
const getGreetingMessage = (nickname: string | undefined): string => {
  if (!nickname) {
    return "WON Journey에 오신 것을 환영합니다";
  }

  const hour = new Date().getHours();

  if (hour >= 5 && hour < 11) {
    // 아침 (5시~11시)
    return `${nickname}님, 좋은 아침이에요!`;
  } else if (hour >= 11 && hour < 17) {
    // 점심/오후 (11시~17시)
    return `${nickname}님, 즐거운 오후 되세요!`;
  } else if (hour >= 17 && hour < 22) {
    // 저녁 (17시~22시)
    return `${nickname}님, 편안한 저녁 되세요!`;
  } else {
    // 밤/새벽 (22시~5시)
    return `${nickname}님, 아름다운 밤이에요!`;
  }
};

export default function HomePage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [marketData, setMarketData] = useState<MarketOverviewWithChartResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [defaultPortfolio, setDefaultPortfolio] = useState<Portfolio | null>(null);
  const [portfolioValue, setPortfolioValue] = useState<{ currentValue: number; returnRate: number } | null>(null);
  const [isPortfolioLoading, setIsPortfolioLoading] = useState(true);
  const [defaultPortfolioId, setDefaultPortfolioId] = useState<number | null>(null);
  const [weatherData, setWeatherData] = useState<WeatherResponse | null>(null);
  const [isWeatherLoading, setIsWeatherLoading] = useState(true);
  const [learningProgress, setLearningProgress] = useState<{ percent: number; completed: number; total: number } | null>(null);
  const [isLearningLoading, setIsLearningLoading] = useState(true);
  // 뉴스는 전역 Context에서 가져오기
  const { getNewsByLimit, isLoading: isNewsLoading, userInterests } = useNews();
  const newsData = getNewsByLimit(10); // 홈페이지는 10개만 표시
  const [isLinkDialogOpen, setIsLinkDialogOpen] = useState(false);
  const [isTermsAgreed, setIsTermsAgreed] = useState(false);
  const [isLinking, setIsLinking] = useState(false);

  useEffect(() => {
    const fetchMarketData = async () => {
      try {
        setIsLoading(true);
        console.log("[HomePage] 시장 데이터 조회 시작");
        const data = await getMarketOverviewWithChart();
        console.log("[HomePage] 시장 데이터 수신:", data);
        setMarketData(data);
      } catch (error) {
        // 에러가 발생해도 다른 기능에 영향 주지 않도록 조용히 처리
        console.error("[HomePage] 시장 데이터 조회 실패:", error);
        setMarketData(null);
        // 에러 상태를 표시하지 않고 null로 설정하여 UI가 깨지지 않도록
      } finally {
        setIsLoading(false);
      }
    };

    fetchMarketData();
    // 5분마다 데이터 갱신 (에러가 있어도 계속 시도)
    const interval = setInterval(() => {
      fetchMarketData().catch((err) => {
        // 인터벌에서 발생한 에러도 조용히 처리
        console.error("[HomePage] 시장 데이터 갱신 실패:", err);
      });
    }, 5 * 60 * 1000);
    return () => clearInterval(interval);
  }, []);

  // 대표 포트폴리오 정보 가져오기
  useEffect(() => {
    const fetchDefaultPortfolio = async () => {
      try {
        setIsPortfolioLoading(true);
        console.log("[HomePage] 대표 포트폴리오 조회 시작");
        
        // 1. 포트폴리오 목록 조회 (먼저 조회)
        const portfolioList = await getPortfolioList().catch((err) => {
          console.warn("[HomePage] 포트폴리오 목록 조회 실패:", err);
          return [];
        });
        
        if (portfolioList.length === 0) {
          console.log("[HomePage] 포트폴리오가 없음");
          setDefaultPortfolio(null);
          setPortfolioValue(null);
          return;
        }
        
        console.log("[HomePage] 포트폴리오 목록:", portfolioList.map(p => ({ id: p.portfolio_id, name: p.name })));

        // 2. 대표 포트폴리오 ID 조회 (실패해도 계속 진행)
        let defaultPortfolioIdValue: number | null = null;
        try {
          defaultPortfolioIdValue = await getDefaultPortfolio();
          console.log("[HomePage] 대표 포트폴리오 ID:", defaultPortfolioIdValue);
        } catch (err) {
          console.warn("[HomePage] 대표 포트폴리오 ID 조회 실패 (첫 번째 포트폴리오 사용):", err);
        }
        
        setDefaultPortfolioId(defaultPortfolioIdValue);
        
        // 대표 포트폴리오가 없거나 목록에 없으면 첫 번째 포트폴리오 사용
        let targetPortfolioId = defaultPortfolioIdValue;
        if (!targetPortfolioId || !portfolioList.find(p => p.portfolio_id === targetPortfolioId)) {
          console.log("[HomePage] 대표 포트폴리오가 없거나 유효하지 않음. 첫 번째 포트폴리오 사용");
          targetPortfolioId = portfolioList[0].portfolio_id;
        }
        
        const targetPortfolioItem = portfolioList.find(p => p.portfolio_id === targetPortfolioId);
        console.log("[HomePage] 사용할 포트폴리오:", targetPortfolioItem);
        
        if (!targetPortfolioItem) {
          console.warn("[HomePage] 포트폴리오를 찾을 수 없음");
          setDefaultPortfolio(null);
          setPortfolioValue(null);
          return;
        }

        // 3. 포트폴리오 상세 정보 및 가치 정보 가져오기 (각각 독립적으로 처리)
        console.log("[HomePage] 포트폴리오 상세 정보 조회 중... (ID:", targetPortfolioId, ")");
        
        // 포트폴리오 상세 정보는 필수
        let portfolioDetail;
        try {
          portfolioDetail = await getPortfolioById(targetPortfolioId);
          console.log("[HomePage] 포트폴리오 상세:", portfolioDetail);
          setDefaultPortfolio(portfolioDetail);
        } catch (err) {
          console.error("[HomePage] 포트폴리오 상세 정보 조회 실패:", err);
          setDefaultPortfolio(null);
          setPortfolioValue(null);
          return;
        }
        
        // 포트폴리오 가치는 선택적 (실패해도 상세 정보는 표시)
        try {
          const valueData = await getPortfolioValue(targetPortfolioId);
          console.log("[HomePage] 포트폴리오 가치:", valueData);
          if (valueData) {
            setPortfolioValue({
              currentValue: valueData.total_current,
              returnRate: valueData.return_rate,
            });
          } else {
            setPortfolioValue(null);
          }
        } catch (err) {
          console.warn("[HomePage] 포트폴리오 가치 조회 실패 (상세 정보는 표시):", err);
          setPortfolioValue(null);
        }
        
        console.log("[HomePage] ✅ 대표 포트폴리오 조회 완료");
      } catch (error) {
        // 예상치 못한 에러만 여기서 처리
        console.error("[HomePage] ❌ 대표 포트폴리오 조회 중 예상치 못한 오류:", error);
        setDefaultPortfolio(null);
        setPortfolioValue(null);
      } finally {
        setIsPortfolioLoading(false);
      }
    };

    if (user) {
      fetchDefaultPortfolio();
    }
  }, [user]);

  // 포트폴리오 가치 주기적 갱신 (에러가 있어도 계속 시도)
  useEffect(() => {
    if (!user || !defaultPortfolio?.portfolio_id) return;

    const updatePortfolioValue = async () => {
      if (!defaultPortfolio?.portfolio_id) return;
      try {
        const valueData = await getPortfolioValue(defaultPortfolio.portfolio_id);
        if (valueData) {
          setPortfolioValue({
            currentValue: valueData.total_current ?? 0,
            returnRate: valueData.return_rate ?? 0,
          });
        }
      } catch (error) {
        // 에러가 발생해도 다른 기능에 영향 주지 않도록 조용히 처리
        console.warn("[HomePage] 포트폴리오 가치 갱신 실패 (다음 갱신 시 재시도):", error);
      }
    };

    // 1분마다 포트폴리오 가치 갱신
    const interval = setInterval(() => {
      updatePortfolioValue().catch((err) => {
        // 인터벌에서 발생한 에러도 조용히 처리
        console.warn("[HomePage] 포트폴리오 가치 갱신 중 오류:", err);
      });
    }, 60 * 1000);
    return () => clearInterval(interval);
  }, [user, defaultPortfolio?.portfolio_id]);

  // 날씨 정보 가져오기 (에러가 있어도 다른 기능에 영향 없음)
  useEffect(() => {
    const fetchWeather = async () => {
      try {
        setIsWeatherLoading(true);
        console.log("[HomePage] 날씨 데이터 조회 시작");
        const data = await getWeather("Seoul");
        console.log("[HomePage] 날씨 데이터:", data);
        setWeatherData(data);
      } catch (error) {
        // 날씨는 선택적 기능이므로 에러가 있어도 조용히 처리
        console.warn("[HomePage] 날씨 데이터 조회 실패 (선택적 기능):", error);
        setWeatherData(null);
      } finally {
        setIsWeatherLoading(false);
      }
    };

    fetchWeather();
    // 10분마다 날씨 데이터 갱신 (에러가 있어도 계속 시도)
    const interval = setInterval(() => {
      fetchWeather().catch((err) => {
        // 인터벌에서 발생한 에러도 조용히 처리
        console.warn("[HomePage] 날씨 데이터 갱신 중 오류:", err);
      });
    }, 10 * 60 * 1000);
    return () => clearInterval(interval);
  }, []);

  // 학습 진도 정보 가져오기 (에러가 있어도 다른 기능에 영향 없음)
  useEffect(() => {
    const fetchLearningProgress = async () => {
      if (!user) return;
      
      try {
        setIsLearningLoading(true);
        console.log("[HomePage] 학습 진도 조회 시작");
        const progress = await getLearningProgress();
        const completedCount = progress.completed_lessons?.length || 0;
        const totalLessons = 20; // 전체 레슨 수 고정
        const percent = totalLessons > 0 ? Math.round((completedCount / totalLessons) * 100) : 0;
        
        setLearningProgress({
          percent,
          completed: completedCount,
          total: totalLessons,
        });
        console.log("[HomePage] 학습 진도:", { percent, completed: completedCount, total: totalLessons });
      } catch (error) {
        // 학습 진도는 선택적 기능이므로 에러가 있어도 조용히 처리
        console.warn("[HomePage] 학습 진도 조회 실패 (선택적 기능):", error);
        setLearningProgress(null);
      } finally {
        setIsLearningLoading(false);
      }
    };

    fetchLearningProgress();
  }, [user]);

  // 뉴스는 전역 Context에서 자동으로 로드되므로 별도 useEffect 불필요
  // Context가 앱 시작 시 자동으로 뉴스를 가져오고, 5분마다 자동 새로고침

  // 날씨 아이콘 선택 함수
  const getWeatherIcon = (icon: string | undefined | null) => {
    if (!icon || typeof icon !== 'string') {
      return <Cloud className="h-8 w-8 text-muted-foreground" />;
    }
    if (icon.includes("01")) return <Sun className="h-8 w-8 text-[var(--wj-yellow)]" />; // 맑음
    if (icon.includes("02")) return <CloudSun className="h-8 w-8 text-[var(--wj-blue)]" />; // 구름 조금
    if (icon.includes("03") || icon.includes("04")) return <Cloud className="h-8 w-8 text-muted-foreground" />; // 구름 많음
    if (icon.includes("09") || icon.includes("10")) return <CloudRain className="h-8 w-8 text-[var(--wj-blue)]" />; // 비
    if (icon.includes("11")) return <CloudRain className="h-8 w-8 text-[var(--wj-purple)]" />; // 천둥번개
    if (icon.includes("13")) return <Cloud className="h-8 w-8 text-muted-foreground" />; // 눈
    return <Cloud className="h-8 w-8 text-gray-400" />;
  };


  // 시장 현황 카드 데이터 준비
  const marketCards = useMemo(() => {
    if (!marketData) return [];
    
    const cardDescriptions: Record<string, string> = {
      "코스피(KOSPI)": "우리나라 대표 대기업들이 얼마나 돈을 잘 벌고 있는지 보여주는 성적표예요.",
      "코스닥(KOSDAQ)": "톡톡 튀는 아이디어를 가진 중소기업이나 바이오, IT 기업들의 성장성을 볼 수 있어요.",
      "원/달러 환율": "외국인 투자자들이 우리나라 시장에 돈을 넣을지 뺄지 예측할 수 있는 가장 중요한 신호등이에요.",
      "달러 인덱스": "전 세계의 돈이 미국으로 쏠리고 있는지, 아니면 다른 나라로 퍼지고 있는지 큰 물줄기를 알려줘요.",
      "S&P500": "미국에서 제일 잘나가는 500개 기업을 모아둔 거라, 세계 경기가 좋은지 나쁜지 판단하는 기준이에요.",
      "다우존스(Dow Jones)": "오랜 역사를 가진 미국의 튼튼한 전통 대기업(우량주)들이 얼마나 안정적인지 확인할 수 있어요.",
      "나스닥(Nasdaq)": "애플, 테슬라처럼 전 세계 기술 트렌드를 이끄는 기술주들의 분위기가 어떤지 알 수 있어요.",
    };
    
    const cardConfigs = [
      {
        key: "kospi",
        title: "코스피",
        description: cardDescriptions["코스피(KOSPI)"],
        data: marketData.kospi ? {
          price: marketData.kospi.price,
          change: marketData.kospi.change,
          change_rate: marketData.kospi.change_rate,
        } : null,
      },
      {
        key: "kosdaq",
        title: "코스닥",
        description: cardDescriptions["코스닥(KOSDAQ)"],
        data: marketData.kosdaq ? {
          price: marketData.kosdaq.price,
          change: marketData.kosdaq.change,
          change_rate: marketData.kosdaq.change_rate,
        } : null,
      },
      {
        key: "us_market",
        title: marketData.us_market?.index_name || "S&P 500",
        description: cardDescriptions["S&P500"],
        data: marketData.us_market ? {
          price: marketData.us_market.price,
          change: marketData.us_market.change,
          change_rate: marketData.us_market.change_rate,
          index_name: marketData.us_market.index_name,
        } : null,
      },
      {
        key: "dow_jones",
        title: marketData.dow_jones?.index_name || "다우존스",
        description: cardDescriptions["다우존스(Dow Jones)"],
        data: marketData.dow_jones ? {
          price: marketData.dow_jones.price,
          change: marketData.dow_jones.change,
          change_rate: marketData.dow_jones.change_rate,
          index_name: marketData.dow_jones.index_name,
        } : null,
      },
      {
        key: "nasdaq",
        title: marketData.nasdaq?.index_name || "나스닥",
        description: cardDescriptions["나스닥(Nasdaq)"],
        data: marketData.nasdaq ? {
          price: marketData.nasdaq.price,
          change: marketData.nasdaq.change,
          change_rate: marketData.nasdaq.change_rate,
          index_name: marketData.nasdaq.index_name,
        } : null,
      },
      {
        key: "exchange_rate",
        title: "원/달러 환율",
        description: cardDescriptions["원/달러 환율"],
        data: marketData.exchange_rate ? {
          rate: marketData.exchange_rate.rate,
          change: marketData.exchange_rate.change,
          change_rate: marketData.exchange_rate.change_rate,
          currency: marketData.exchange_rate.currency,
        } : null,
      },
      {
        key: "dollar_index",
        title: marketData.dollar_index?.index_name || "달러 인덱스",
        description: cardDescriptions["달러 인덱스"],
        data: marketData.dollar_index ? {
          price: marketData.dollar_index.price,
          change: marketData.dollar_index.change,
          change_rate: marketData.dollar_index.change_rate,
          index_name: marketData.dollar_index.index_name,
        } : null,
      },
    ];

    return cardConfigs
      .filter(config => config.data !== null)
      .map(config => (
        <MarketOverviewCard
          key={config.key}
          title={config.title}
          data={config.data}
          isLoading={false}
          description={config.description}
        />
      ));
  }, [marketData]);

  // 뉴스 카드 데이터 준비
  const newsCards = useMemo(() => {
    if (isNewsLoading) {
      return [
        <Card key="loading" className="min-w-[280px]">
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        </Card>
      ];
    }

    // 관심 설정이 없거나 뉴스가 없을 때
    if (userInterests.length === 0 || newsData.length === 0) {
      return [
        <Card 
          key="empty" 
          className="min-w-[280px] cursor-pointer hover:shadow-lg transition-all"
          onClick={() => navigate("/app/news")}
        >
          <div className="flex flex-col items-center justify-center py-8 space-y-2">
            <p className="text-base font-medium text-foreground">관심 테마가 없습니다!</p>
            <p className="text-sm text-muted-foreground">관심 종목을 설정해보세요</p>
          </div>
        </Card>
      ];
    }

    return newsData.map((news) => (
      <Card
        key={news.id}
        className="min-w-[280px] cursor-pointer hover:shadow-lg transition-all"
        onClick={() => navigate(`/app/news?newsId=${news.id}`)}
      >
        <div className="space-y-2">
          <div className="flex items-start justify-between gap-2">
            <h3 className="text-base font-semibold text-foreground line-clamp-2 flex-1">
              {news.title || "제목 없음"}
            </h3>
            {news.sentiment && Object.keys(news.sentiment).length > 0 && (
              <div className="flex flex-wrap gap-1 flex-shrink-0">
                {Object.entries(news.sentiment).slice(0, 2).map(([company, sentiment]) => (
                  <span
                    key={company}
                    className={`text-xs px-2 py-1 rounded ${
                      sentiment === "긍정"
                        ? "bg-status-success text-[var(--status-success)]"
                        : sentiment === "부정"
                        ? "bg-status-danger text-[var(--status-danger)]"
                        : "bg-muted text-foreground"
                    }`}
                  >
                    {company}
                  </span>
                ))}
              </div>
            )}
          </div>
          {news.summary && (
            <p className="text-sm text-muted-foreground line-clamp-2">
              {news.summary}
            </p>
          )}
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>{news.keyword || news.theme_keyword || news.industry || "일반"}</span>
            {news.created_at && (
              <span>{new Date(news.created_at).toLocaleDateString("ko-KR")}</span>
            )}
          </div>
        </div>
      </Card>
    ));
  }, [newsData, isNewsLoading, userInterests, navigate]);


  return (
    <div className="bg-background h-full overflow-hidden flex flex-col">
      <div className="flex-1 overflow-y-auto p-6 md:p-8 lg:p-12">
        <div className="max-w-7xl mx-auto space-y-6 relative">
        {/* 헤더 */}
        <div className="relative w-full">
          {/* 비디오를 컨테이너 기준으로 배치 */}
          <div className="absolute -left-10 top-[calc(50%-117px)] z-10 hidden md:block">
            <WelcomeImage />
          </div>
          <Card className="w-full">
            <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                {/* 비디오 공간 확보 */}
                <div className="w-16 h-16 flex-shrink-0 hidden md:block" />
                <div>
                  <h1 className="text-3xl md:text-4xl font-bold text-foreground">
                    {getGreetingMessage(user?.nickname)}
                  </h1>
                  <p className="text-muted-foreground mt-1">
                    스마트한 투자 관리를 시작해보세요
                  </p>
                </div>
              </div>
            
            {/* 날씨 정보 - 데이터가 있을 때만 표시 */}
            {!isWeatherLoading && weatherData && weatherData.temperature !== undefined && weatherData.icon && (
              <div className="flex items-center gap-3 px-4 py-2 rounded-lg bg-surface border border-[var(--border)]">
                <div className="flex items-center justify-center">
                  {getWeatherIcon(weatherData.icon)}
                </div>
                <div className="flex flex-col">
                  <div className="flex items-baseline gap-2">
                    <span className="text-2xl font-bold text-foreground">
                      {weatherData.temperature}°
                    </span>
                    <span className="text-sm text-muted-foreground">C</span>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {weatherData.description}
                  </span>
                  <div className="flex items-center gap-3 mt-1">
                    <span className="text-xs text-muted-foreground">
                      습도 {weatherData.humidity}%
                    </span>
                    <span className="text-xs text-muted-foreground">
                      풍속 {weatherData.wind_speed}m/s
                    </span>
                  </div>
                </div>
              </div>
            )}
            {isWeatherLoading && (
              <div className="flex items-center gap-3 px-4 py-2 rounded-lg bg-surface border border-[var(--border)]">
                <div className="animate-pulse">
                  <Cloud className="h-8 w-8 text-gray-400" />
                </div>
                <div className="flex flex-col gap-1">
                  <div className="h-6 w-16 bg-muted rounded"></div>
                  <div className="h-3 w-20 bg-muted rounded"></div>
                </div>
              </div>
            )}
          </div>
        </Card>
        </div>

        {/* 시장 개요 카드와 내 포트폴리오 카드 */}
        <div className="flex flex-col lg:flex-row gap-6 items-start">
          {/* 시장 개요 카드 - 슬라이딩 */}
          <div className="w-full lg:w-2/3">
            <h2 className="text-xl font-semibold text-foreground mb-4">시장 현황</h2>
            {isLoading ? (
              <Card className="w-full">
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              </Card>
            ) : !marketData ? (
              <Card className="w-full">
                <div className="flex items-center justify-center py-8">
                  <p className="text-sm text-muted-foreground">시장 데이터를 불러올 수 없습니다</p>
                </div>
              </Card>
            ) : (
              <InfiniteMovingCards
                items={marketCards}
                direction="right"
                speed={40}
                pauseOnHover={true}
              />
            )}
          </div>

          {/* 내 포트폴리오 카드 */}
          {user && (
            <div className="w-full lg:w-1/3">
              <h2 className="text-xl font-semibold text-foreground mb-4">내 포트폴리오</h2>
              <div>
              {isPortfolioLoading ? (
                <Card className="mb-6 bg-gradient-to-br from-brand-main/5 to-brand-sub2/5 border-brand-main/20" loading>
                </Card>
              ) : defaultPortfolio ? (
                <Card 
                  className="mb-6 bg-gradient-to-br from-brand-main/5 to-brand-sub2/5 border-brand-main/20 cursor-pointer hover:shadow-lg transition-all duration-300"
                  onClick={() => navigate("/app/portfolio")}
                >
                  <div className="space-y-4">
                    {/* Header with name */}
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Star
                          className={`h-5 w-5 ${
                            defaultPortfolio.portfolio_id === defaultPortfolioId
                              ? "text-[var(--wj-yellow)] fill-current"
                              : "text-muted-foreground"
                          }`}
                        />
                        <h3 className="font-semibold text-lg">{defaultPortfolio.name}</h3>
                      </div>
                    </div>

                    {/* Financial Info */}
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
                      <div>
                        <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                          총 예산
                        </p>
                        <p className="text-sm font-medium mt-1">₩{defaultPortfolio.budget.toLocaleString("ko-KR")}</p>
                      </div>

                      {portfolioValue?.currentValue !== undefined ? (
                        <div>
                          <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                            현재 가치
                          </p>
                          <p
                            className={`text-sm font-medium mt-1 ${
                              portfolioValue.currentValue >= defaultPortfolio.budget ? "text-status-success" : "text-status-danger"
                            }`}
                          >
                            ₩{portfolioValue.currentValue.toLocaleString("ko-KR")}
                          </p>
                        </div>
                      ) : (
                        <div>
                          <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                            현재 가치
                          </p>
                          <div className="flex items-center gap-2 mt-1">
                            <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                            <p className="text-sm text-muted-foreground">로딩 중...</p>
                          </div>
                        </div>
                      )}

                      {portfolioValue?.returnRate !== undefined ? (
                        <div>
                          <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                            등락률
                          </p>
                          <p
                            className={`text-sm font-medium mt-1 ${portfolioValue.returnRate >= 0 ? "text-status-success" : "text-status-danger"}`}
                          >
                            {portfolioValue.returnRate >= 0 ? "+" : ""}
                            {portfolioValue.returnRate.toFixed(2)}%
                          </p>
                        </div>
                      ) : (
                        <div>
                          <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
                            등락률
                          </p>
                          <div className="flex items-center gap-2 mt-1">
                            <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                            <p className="text-sm text-muted-foreground">로딩 중...</p>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </Card>
              ) : (
                <Card className="mb-6 bg-gradient-to-br from-brand-main/5 to-brand-sub2/5 border-brand-main/20">
                  <div className="flex flex-col items-center justify-center p-8 space-y-6">
                    <div className="text-center space-y-2">
                      <p className="text-lg font-medium text-foreground">
                        포트폴리오가 없습니다
                      </p>
                      <p className="text-sm text-muted-foreground">
                        먼저 포트폴리오를 생성해주세요
                      </p>
                    </div>

                    <div className="grid grid-cols-2 gap-3 w-full max-w-md">
                      <Button
                        type="primary"
                        onClick={() => navigate('/app/portfolio/create')}
                        icon={<PlusCircle className="h-4 w-4" />}
                      >
                        생성하기
                      </Button>
                      <Button
                        className="bg-status-success hover:bg-status-success/90 text-white"
                        onClick={() => setIsLinkDialogOpen(true)}
                        icon={<LinkIcon className="h-4 w-4" />}
                      >
                        연동하기
                      </Button>
                    </div>
                  </div>
                </Card>
              )}
              </div>
            </div>
          )}
        </div>

        {/* 학습 진도 카드와 관심 뉴스 */}
        {user && (
          <div className="flex flex-col lg:flex-row gap-6 items-start">
            {/* 학습 진도 카드 */}
            <div className="w-full lg:w-1/3">
              <h2 className="text-xl font-semibold text-foreground mb-4">학습 진도</h2>
              <Card
                className="cursor-pointer hover:shadow-lg transition-all"
                onClick={() => navigate("/app/learning")}
              >
                {isLearningLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                  </div>
                ) : learningProgress ? (
                  <div className="flex items-center justify-center py-4 gap-6">
                    <Progress
                      type="circle"
                      percent={learningProgress.percent}
                      strokeColor={{
                        '0%': 'var(--brand-main)',
                        '100%': 'var(--brand-sub2)',
                      }}
                      size={120}
                    />
                    <div className="flex flex-col justify-center">
                      <div className="flex items-center gap-2 mb-2">
                        <GraduationCap className="h-5 w-5 text-[var(--brand-main)]" />
                        <span className="text-lg font-bold text-foreground">
                          {learningProgress.percent}%
                        </span>
                      </div>
                      <div className="text-sm text-muted-foreground">
                        완료: {learningProgress.completed}개 / 전체: {learningProgress.total}개
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center py-8">
                    <GraduationCap className="h-12 w-12 text-muted-foreground mb-2" />
                    <p className="text-sm text-muted-foreground">학습 진도를 불러올 수 없습니다</p>
                  </div>
                )}
              </Card>
            </div>

            {/* 관심 뉴스 카드 */}
            <div className="w-full lg:w-2/3">
              <h2 className="text-xl font-semibold text-foreground mb-4">관심 뉴스</h2>
              <InfiniteMovingCards
                items={newsCards}
                direction="right"
                speed={40}
                pauseOnHover={true}
              />
            </div>
          </div>
        )}

        </div>
      </div>

      {/* 포트폴리오 연동 Modal */}
      <Modal
        open={isLinkDialogOpen}
        onCancel={() => {
          if (!isLinking) {
            setIsLinkDialogOpen(false);
            setIsTermsAgreed(false);
          }
        }}
        onOk={async () => {
          setIsLinking(true);
          try {
            await new Promise((resolve) => setTimeout(resolve, 5000));
            const portfolioName = `내 포트폴리오 (${new Date().toLocaleDateString("ko-KR")} 연동)`;
            await createPortfolioFromMyData(portfolioName);
            alert("포트폴리오가 생성되었습니다!");
            window.location.reload();
          } catch (error: any) {
            console.error("포트폴리오 연동 실패:", error);
            const errorMessage = error.response?.data?.error?.description ||
                                error.response?.data?.message ||
                                "포트폴리오 연동에 실패했습니다.";
            alert(errorMessage);
          } finally {
            setIsLinking(false);
            setIsLinkDialogOpen(false);
            setIsTermsAgreed(false);
          }
        }}
        okText="연동하기"
        cancelText="취소"
        okButtonProps={{
          disabled: !isTermsAgreed || isLinking,
          className: isTermsAgreed ? "bg-status-success hover:bg-status-success/90 text-white" : "",
        }}
        cancelButtonProps={{ disabled: isLinking }}
        title="내 포트폴리오 연동하기"
        width={500}
      >
        {isLinking && (
          <div className="absolute inset-0 bg-background/80 backdrop-blur-sm flex items-center justify-center z-50 rounded-lg">
            <div className="flex flex-col items-center gap-3">
              <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-main)]" />
              <p className="text-sm font-medium">포트폴리오 연동 중...</p>
            </div>
          </div>
        )}

        <p className="mb-4">실제 계좌의 포트폴리오 정보를 연동하여 자동으로 가져올 수 있습니다.</p>

        <div className="space-y-4 py-4">
          {/* 마이데이터 이용 약관 */}
          <div className="rounded-lg border p-4 space-y-3">
            <h4 className="text-sm font-semibold text-foreground">
              마이데이터 이용 약관 (필수)
            </h4>
            <div className="text-xs text-muted-foreground space-y-2 max-h-40 overflow-y-auto">
              <p>
                본 서비스는 마이데이터 서비스를 통해 고객님의 금융 정보를 수집합니다.
              </p>
              <p>
                <strong>수집 항목:</strong> 계좌 잔액, 보유 종목, 평가 금액, 수익률 등
              </p>
              <p>
                <strong>이용 목적:</strong> 포트폴리오 자동 생성 및 분석 서비스 제공
              </p>
              <p>
                <strong>보유 기간:</strong> 회원 탈퇴 시까지 또는 동의 철회 시까지
              </p>
              <p className="text-status-danger">
                본 약관에 동의하지 않을 경우 포트폴리오 연동 서비스를 이용하실 수 없습니다.
              </p>
            </div>
          </div>

          {/* 동의 체크박스 */}
          <div className="flex items-start space-x-3 rounded-lg border p-4 bg-accent/30">
            <Checkbox
              checked={isTermsAgreed}
              onChange={(e) => setIsTermsAgreed(e.target.checked)}
            />
            <label className="text-sm font-medium leading-none cursor-pointer select-none">
              마이데이터 이용 약관에 동의합니다
            </label>
          </div>
        </div>
      </Modal>
    </div>
  );
}

