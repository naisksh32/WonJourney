import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { FsSearch } from "./components/FsSearch";
import { FsDetailPage } from "./components/FsDetailView";
import { FsSearchAsset } from "./types/fs";

export function FsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedStock, setSelectedStock] = useState<FsSearchAsset | null>(null);

  const handleStockSelect = (stock: FsSearchAsset) => {
    setSelectedStock(stock);
    // URL 쿼리 파라미터 업데이트
    setSearchParams({ stock: stock.name });
  };

  // URL 쿼리 파라미터에서 종목명 읽어서 자동 검색
  useEffect(() => {
    const stockName = searchParams.get("stock");
    if (stockName && !selectedStock) {
      // 종목명으로 검색 API 호출
      const searchStock = async () => {
        try {
          const res = await fetch(
            `http://localhost:8000/api/v1/fs/search?term=${encodeURIComponent(stockName)}`
          );
          const data = await res.json();
          const results = data.data || data;
          
          // 정확히 일치하는 종목 찾기
          const exactMatch = results.find(
            (stock: FsSearchAsset) => stock.name === stockName
          );
          
          if (exactMatch) {
            setSelectedStock(exactMatch);
          } else if (results.length > 0) {
            // 정확히 일치하지 않으면 첫 번째 결과 사용
            setSelectedStock(results[0]);
          }
        } catch (err) {
          console.error("종목 검색 실패", err);
        }
      };
      
      searchStock();
    }
  }, [searchParams, selectedStock]);

  return (
    <div className="p-8 max-w-full mx-auto">
      <div className="mb-8">
        <h1 className="text-4xl font-extrabold mb-2 text-[var(--foreground)]">
          재무 분석
        </h1>
        <p className="text-md text-[var(--muted-foreground)]">
          관심 있는 기업의 재무 상태와 주요 지표를 분석하고 시각화합니다.
        </p>
      </div>

      {/* 검색 컴포넌트 */}
      <div className="mb-8 max-w-lg mx-auto">
        <FsSearch
          onStockSelect={handleStockSelect}
          currentStockName={searchParams.get("stock") || selectedStock?.name || null}
        />
      </div>

      {/* 상세 정보 또는 초기 안내 메시지 */}
      <div className="mt-4">
        {selectedStock ? (
          <FsDetailPage dartNo={selectedStock.dart_no} />
        ) : (
          <div className="text-center py-16 px-8 wj-card bg-[var(--surface-elevated)]">
            <h2 className="text-xl font-bold text-[var(--foreground)]">
              기업을 검색하여 재무 분석을 시작하세요.
            </h2>
            <p className="text-[var(--muted-foreground)] mt-2">
              상단 검색창에 종목명 또는 코드를 입력하면 상세한 재무 정보를 확인할 수 있습니다.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
