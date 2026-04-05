import { useState, useEffect, useRef } from "react";
import { Card, Input, Button, Checkbox, Select } from "antd";
import { Calculator, Search, Check } from "lucide-react";
const { Search: InputSearch } = Input;
import { PortfolioAsset } from "@/features/portfolio/types/portfolio";

interface AssetAddFormProps {
  remainingBudget: number;
  onAddAsset: (asset: Omit<PortfolioAsset, "id" | "amount">, shouldMerge?: boolean) => void;
  existingAssets: PortfolioAsset[];
  totalBudget?: number; // 총 예산 (스크롤 트리거용)
}

interface FormErrors {
  selectedStock?: string;
  quantity?: string;
  customPrice?: string;
  cashAmount?: string;
  cashName?: string;
  global?: string;
}

interface SearchAsset {
  asset_code: string;
  asset_name: string;
  asset_type: string;
  sector: string;
}

export function AssetAddForm({ remainingBudget, onAddAsset, existingAssets, totalBudget = 0 }: AssetAddFormProps) {
  const [assetType, setAssetType] = useState("주식");
  const [stockType, setStockType] = useState<"individual" | "etf">("individual");

  const [stocks, setStocks] = useState<any[]>([]);
  const [sectorOptions, setSectorOptions] = useState<{ label: string; stocks: any[] }[]>([]);

  const [selectedSector, setSelectedSector] = useState("");
  const [selectedStock, setSelectedStock] = useState("");
  const [currentPrice, setCurrentPrice] = useState<number | null>(null);

  const [quantity, setQuantity] = useState("");
  const [useCustomPrice, setUseCustomPrice] = useState(false);
  const [customPrice, setCustomPrice] = useState("");

  const [cashAmount, setCashAmount] = useState("");
  const [cashName, setCashName] = useState("");

  const [purchaseDate, setPurchaseDate] = useState(
    new Date().toISOString().split("T")[0]
  );

  // 🔥 검색 기능 추가
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResults, setSearchResults] = useState<SearchAsset[]>([]);

  const [error, setError] = useState<FormErrors>({});
  const errorRefs = useRef<{ [key: string]: HTMLSpanElement | null }>({});
  const quantityInputRef = useRef<HTMLInputElement>(null);
  const customPriceInputRef = useRef<HTMLInputElement>(null);
  
  // 🔥 입력 전 값 저장 (onBlur 시 복원용)
  const previousQuantity = useRef<string>("");
  const previousCustomPrice = useRef<string>("");
  const previousCashName = useRef<string>("");
  const previousCashAmount = useRef<string>("");
  const previousSearchTerm = useRef<string>("");

  // 🔥 단계별 진행 상태 관리
  const [stockTypeConfirmed, setStockTypeConfirmed] = useState(false); // 주식인 경우 개별/ETF 선택 확인 여부
  const [cashNameConfirmed, setCashNameConfirmed] = useState(false); // 현금 이름 확인 여부

  // 🔥 주식이 선택되고 stockType이 이미 설정되어 있으면 자동으로 stockTypeConfirmed를 true로 설정
  useEffect(() => {
    if (assetType === "주식" && stockType && !stockTypeConfirmed) {
      setStockTypeConfirmed(true);
    }
  }, [assetType, stockType]);
  
  // 🔥 스크롤을 위한 ref
  const sectorSelectRef = useRef<HTMLDivElement>(null);
  const stockSelectRef = useRef<HTMLDivElement>(null);
  const quantityInputRefWrapper = useRef<HTMLDivElement>(null);
  const cashAmountRef = useRef<HTMLDivElement>(null);
  const prevTotalBudget = useRef(0);

  // 🔥 총 예산이 입력되면 산업/섹터 선택 영역으로 스크롤 (다른 요소들과 동일한 방식)
  useEffect(() => {
    const wasZero = prevTotalBudget.current === 0;
    const isNowPositive = totalBudget > 0;
    
    if (wasZero && isNowPositive && assetType === "주식" && stockType) {
      // stockTypeConfirmed를 강제로 true로 설정
      if (!stockTypeConfirmed) {
        setStockTypeConfirmed(true);
      }
      
      // 섹터 선택 영역이 렌더링될 때까지 기다린 후 스크롤
      const scrollToSector = () => {
        if (sectorSelectRef.current) {
          sectorSelectRef.current.scrollIntoView({
            behavior: 'smooth',
            block: 'center',
            inline: 'nearest'
          });
        } else {
          // 아직 렌더링되지 않았으면 다시 시도
          setTimeout(scrollToSector, 100);
        }
      };
      
      // 충분한 지연 후 스크롤 (다른 요소들과 동일하게 300ms)
      setTimeout(scrollToSector, 800);
    }
    
    prevTotalBudget.current = totalBudget;
  }, [totalBudget, assetType, stockType, stockTypeConfirmed]);

  useEffect(() => {
    async function fetchStocks() {
      try {
        const res = await fetch("http://localhost:8000/api/v1/market/assets");
        const data = await res.json();
        const assetData = data.data || data;

        setStocks(assetData);

        const grouped = Array.from(
          assetData.reduce(
            (map: Map<string, any[]>, item: any) => {
              const key = item.sector || "기타";
              if (!map.has(key)) map.set(key, []);
              map.get(key)!.push(item);
              return map;
            },
            new Map()
          )
        ).map((entry: unknown) => {
          const [label, items] = entry as [string, any[]];
          return { label, stocks: items };
        });
        setSectorOptions(grouped);
      } catch (err) {
        console.error("자산 목록 불러오기 실패", err);
      }
    }

    fetchStocks();
  }, []);

  // 🔥 검색 디바운싱 (클라이언트 측 필터링 - 모든 자산 유형 포함)
  useEffect(() => {
    if (searchTerm.length < 1) {
      setSearchResults([]);
      return;
    }

    const delayDebounceFn = setTimeout(() => {
      // 🔥 모든 자산 유형(주식, ETF, 채권)을 검색 대상에 포함
      const filtered = stocks.filter((stock) => {
        // 현금(CH) 제외
        if (stock.asset_type === "CH") return false;

        const matchesSearch =
          stock.asset_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
          stock.asset_code.toLowerCase().includes(searchTerm.toLowerCase());

        return matchesSearch;
      });

      setSearchResults(filtered.slice(0, 10)); // 최대 10개만 표시
    }, 300);

    return () => clearTimeout(delayDebounceFn);
  }, [searchTerm, stocks]);

  // 🔥 에러 발생 시 자동 스크롤
  useEffect(() => {
    const errorKey = Object.keys(error).find(key => error[key as keyof FormErrors]);
    if (errorKey && errorRefs.current[errorKey]) {
      errorRefs.current[errorKey]?.scrollIntoView({
        behavior: 'smooth',
        block: 'center'
      });
    }
  }, [error]);

  // 🔥 자산 선택 시 수량 입력창으로 포커스 이동 및 스크롤
  useEffect(() => {
    if (selectedStock && quantityInputRefWrapper.current) {
      // 약간의 지연을 두어 DOM이 업데이트된 후 포커스 및 스크롤
      setTimeout(() => {
        // Ant Design Input은 내부 구조가 다르므로 wrapper로 스크롤
        quantityInputRefWrapper.current?.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
          inline: 'nearest'
        });
        // 자산 선택 시 이전 수량 값 초기화
        previousQuantity.current = "";
      }, 100);
    }
  }, [selectedStock]);

  // 🔥 수량 입력 완료 시 금액 입력창으로 포커스 이동 (엔터/확인버튼 클릭 시)
  const handleQuantityConfirm = () => {
    if (quantity && parseFloat(quantity) > 0) {
      previousQuantity.current = quantity;
      // 가격 직접 입력은 체크박스로 사용자가 직접 선택하도록 변경
      // 금액 입력창으로 포커스 이동 (가격 직접 입력이 체크되어 있을 때만)
      if (useCustomPrice) {
        setTimeout(() => {
          // Ant Design Input은 내부 구조가 다르므로 wrapper를 찾아서 스크롤
          const inputElement = customPriceInputRef.current;
          if (inputElement) {
            const wrapper = inputElement.closest('div');
            wrapper?.scrollIntoView({
              behavior: 'smooth',
              block: 'center',
              inline: 'nearest'
            });
          }
        }, 100);
      }
    }
  };

  // 🔥 검색 결과 클릭 시 입력창에만 기입 (확정은 엔터/확인버튼으로)
  const handleSearchItemClick = (asset: SearchAsset) => {
    // 입력창에만 값 설정 (확정은 아님)
    setSearchTerm(asset.asset_name);
    setSearchResults([]);
  };

  // 🔥 검색 결과 확정 (엔터나 확인버튼 클릭 시)
  const handleSearchConfirm = async () => {
    // 검색어로 자산 찾기
    const matchedAsset = stocks.find(
      (stock) =>
        stock.asset_name === searchTerm ||
        stock.asset_code === searchTerm ||
        stock.asset_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        stock.asset_code.toLowerCase().includes(searchTerm.toLowerCase())
    );

    if (!matchedAsset) {
      setError({ selectedStock: "일치하는 자산을 찾을 수 없습니다." });
      return;
    }

    const asset: SearchAsset = {
      asset_code: matchedAsset.asset_code,
      asset_name: matchedAsset.asset_name,
      asset_type: matchedAsset.asset_type,
      sector: matchedAsset.sector || "기타",
    };

    // 🔥 입력 필드 초기화 (수량, 가격 등)
    setQuantity("");
    setCustomPrice("");
    setUseCustomPrice(false);
    setError({});

    // 🔥 자산 유형에 따라 라디오 버튼 자동 변경
    if (asset.asset_type === "ST") {
      setAssetType("주식");
      setStockType("individual");
    } else if (asset.asset_type === "EF") {
      setAssetType("주식");
      setStockType("etf");
    } else if (asset.asset_type === "BD") {
      setAssetType("채권");
    }

    // 섹터 설정
    setSelectedSector(asset.sector || "기타");

    // 종목 설정
    setSelectedStock(asset.asset_code);

    // 검색 초기화
    setSearchResults([]);
    previousSearchTerm.current = asset.asset_name;

    // 현재가 조회
    try {
      const res = await fetch(`http://localhost:8000/api/v1/market/stock-price/${asset.asset_code}`);
      const data = await res.json();
      const price = Number(data.data?.price || data.price);

      setCurrentPrice(price);
    } catch {
      setCurrentPrice(null);
    }
  };

  const handleSelectStock = async (code: string) => {
    setSelectedStock(code);

    try {
      const res = await fetch(`http://localhost:8000/api/v1/market/stock-price/${code}`);
      const data = await res.json();
      const price = Number(data.data?.price || data.price);

      setCurrentPrice(price);
      if (useCustomPrice) setCustomPrice(price.toString());
    } catch {
      setCurrentPrice(null);
    }
  };

  const parsedCustomPrice = parseFloat(customPrice);

  const finalPrice = useCustomPrice
    ? (isNaN(parsedCustomPrice) ? 0 : parsedCustomPrice)
    : (currentPrice || 0);

  const totalAmount =
    finalPrice * (parseFloat(quantity) || 0);


  const reset = () => {
    setSelectedSector("");
    setSelectedStock("");
    setQuantity("");
    setCustomPrice("");
    setCurrentPrice(null);
    setUseCustomPrice(false);
    setCashAmount("");
    setCashName("");
    setSearchTerm("");
    setSearchResults([]);
    setPurchaseDate(new Date().toISOString().split("T")[0]);
    setError({});
    setStockTypeConfirmed(false);
    setCashNameConfirmed(false);
  };

  const createInputHandler =
    (setState: any, errorKey: keyof FormErrors) =>
    (e: any) => {
      const filtered = e.target.value.replace(/[^0-9]/g, "").replace(/^0+/, "");
      setState(filtered);
    };

  const handleAddAsset = () => {
    setError({});
    const newErr: FormErrors = {};
    let bad = false;

    // 여러 필드가 비어있으면 통합 메시지
    const emptyCount = [
      !selectedStock,
      !quantity || parseFloat(quantity) <= 0,
      useCustomPrice && (!customPrice || finalPrice <= 0)
    ].filter(Boolean).length;

    if (emptyCount >= 2 || (!selectedStock && (!quantity || parseFloat(quantity) <= 0))) {
      return setError({ global: "자산 정보를 입력하세요!" });
    }

    if (!selectedStock) {
      newErr.selectedStock = "종목을 선택하세요!";
      bad = true;
    }

    if (!quantity || parseFloat(quantity) <= 0) {
      newErr.quantity = "정확한 수량을 입력해주세요!";
      bad = true;
    }

    if (useCustomPrice && (!customPrice || finalPrice <= 0)) {
      newErr.customPrice = "정확한 가격을 입력해주세요!";
      bad = true;
    }

    if (bad) return setError(newErr);

    if (totalAmount > remainingBudget) {
      return setError({ global: "예산을 초과했습니다!" });
    }

    const target = stocks.find(s => s.asset_code === selectedStock);
    if (!target) return;

    // 🔥 중복 체크 (잉여금 제외)
    const existingAsset = existingAssets.find(
      a => a.asset_name === target.asset_name && a.asset_name !== "잉여금"
    );

    let shouldMerge = false;
    if (existingAsset) {
      const confirmed = window.confirm(
        `"${target.asset_name}"은(는) 포트폴리오에 존재하는 항목입니다.\n추가하시겠습니까?\n\n확인 시 기존 자산과 합산됩니다.`
      );

      if (!confirmed) {
        return; // 취소하면 추가 안 함
      }

      shouldMerge = true; // 확인하면 합산
    }

    onAddAsset({
      asset_code: target.asset_code,
      asset_name: target.asset_name,
      asset_type: target.asset_type,
      sector: target.sector,
      purchase_price: finalPrice,
      quantity: parseFloat(quantity),
      purchased_at: purchaseDate,
    }, shouldMerge);

    reset();
  };

  const handleAddCash = () => {
    setError({});
    const newErr: FormErrors = {};
    const amt = parseFloat(cashAmount);

    // 두 필드가 모두 비어있으면 통합 메시지
    if (!cashName.trim() && (!cashAmount || amt <= 0)) {
      return setError({ global: "자산 정보를 입력하세요!" });
    }

    if (!cashName.trim()) newErr.cashName = "자산 이름을 입력하세요!";
    if (!cashAmount || amt <= 0) newErr.cashAmount = "금액을 입력하세요!";

    if (Object.keys(newErr).length > 0) return setError(newErr);

    if (amt > remainingBudget) {
      return setError({ global: "예산을 초과했습니다!" });
    }

    // 🔥 중복 체크 (잉여금 제외)
    const existingAsset = existingAssets.find(
      a => a.asset_name === cashName && cashName !== "잉여금"
    );

    let shouldMerge = false;
    if (existingAsset) {
      const confirmed = window.confirm(
        `"${cashName}"은(는) 포트폴리오에 존재하는 항목입니다.\n추가하시겠습니까?\n\n확인 시 기존 자산과 합산됩니다.`
      );

      if (!confirmed) {
        return; // 취소하면 추가 안 함
      }

      shouldMerge = true; // 확인하면 합산
    }

    onAddAsset({
      asset_code: null,
      asset_name: cashName,
      asset_type: "CH",
      sector: null,
      purchase_price: amt,
      quantity: 1,
      purchased_at: purchaseDate,
    }, shouldMerge);

    reset();
  };

  const getCurrentAssetTypeCode = () => {
    if (assetType === "채권") return "BD";
    if (assetType === "주식") return stockType === "individual" ? "ST" : "EF";
    return null;
  };

  return (
    <Card className="p-8 wj-card">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-foreground">자산 추가</h3>

        {/* 🔥 자산 정보 통합 에러 */}
        {error.global && (
          <span
            ref={(el) => { errorRefs.current['global'] = el; }}
            className="text-sm text-status-danger ml-2"
          >
            {error.global}
          </span>
        )}
      </div>

      <div className="mb-6">
        <div className="flex items-end gap-6">
          <div className="flex-1">
            <label className="text-foreground">자산 유형</label>
            <div className="flex gap-4 mt-2">
              {["주식", "채권", "현금"].map(t => (
                <label key={t} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    checked={assetType === t}
                    onChange={() => {
                      setAssetType(t as any);
                      reset();
                    }}
                  />
                  <span className="text-sm text-foreground">{t}</span>
                </label>
              ))}
            </div>
          </div>

          {/* 🔥 빠른 검색을 자산 유형과 같은 행에 배치 */}
          {assetType !== "현금" && (
            <div className="flex-1">
              <label className="text-foreground">빠른 검색</label>
              <div className="relative mt-2">
                <InputSearch
                  placeholder="이름 또는 코드"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  onFocus={() => {
                    // 포커스 시 현재 값을 이전 값으로 저장
                    previousSearchTerm.current = searchTerm;
                  }}
                  onSearch={(value, e) => {
                    handleSearchConfirm();
                    // 포커스 해제
                    if (e?.currentTarget) {
                      e.currentTarget.blur();
                    }
                  }}
                  enterButton={<Check className="h-4 w-4" />}
                />

                {/* 검색 결과 드롭다운 */}
                {searchResults.length > 0 && (
                  <div className="absolute z-20 w-full min-w-[400px] bg-card wj-select mt-1 rounded-lg border max-h-96 overflow-y-auto shadow-lg">
                    {searchResults.map((asset) => (
                      <div
                        key={asset.asset_code}
                        className="p-3 cursor-pointer hover:bg-accent flex justify-between text-sm"
                        onClick={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          handleSearchItemClick(asset);
                        }}
                      >
                        <span className="font-medium">{asset.asset_name}</span>
                        <span className="text-muted-foreground">{asset.asset_code}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
            {/* ========================== */}
      {/*   주식/ETF/채권 선택       */}
      {/* ========================== */}
      {assetType !== "현금" && (
        <>
          {/* 주식일 경우 개별/ETF 선택 */}
          {assetType === "주식" && (
            <div className="slide-transition slide-visible max-h-[100px]">
              <label className="text-foreground">투자 형태</label>

              <div className="flex gap-4 mt-2">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    checked={stockType === "individual"}
                    onChange={() => {
                      setStockType("individual");
                      setSelectedSector("");
                      setSelectedStock("");
                      setQuantity("");
                      setCustomPrice("");
                      setUseCustomPrice(false);
                      setError({});
                      if (!stockTypeConfirmed) {
                        setStockTypeConfirmed(true);
                        setTimeout(() => {
                          sectorSelectRef.current?.scrollIntoView({
                            behavior: 'smooth',
                            block: 'center',
                            inline: 'nearest'
                          });
                        }, 300);
                      }
                    }}
                  />
                  <span className="text-foreground">개별 종목</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    checked={stockType === "etf"}
                    onChange={() => {
                      setStockType("etf");
                      setSelectedSector("");
                      setSelectedStock("");
                      setQuantity("");
                      setCustomPrice("");
                      setUseCustomPrice(false);
                      setError({});
                      if (!stockTypeConfirmed) {
                        setStockTypeConfirmed(true);
                        setTimeout(() => {
                          sectorSelectRef.current?.scrollIntoView({
                            behavior: 'smooth',
                            block: 'center',
                            inline: 'nearest'
                          });
                        }, 300);
                      }
                    }}
                  />
                  <span className="text-foreground">ETF</span>
                </label>
              </div>
            </div>
          )}

          {/* 섹터 선택 - 주식인 경우 stockTypeConfirmed가 true일 때만 표시 */}
          {((assetType === "주식" && stockTypeConfirmed) || assetType === "채권") && (
            <div
              ref={sectorSelectRef}
              className={`slide-transition ${
                (assetType === "주식" && stockTypeConfirmed) || assetType === "채권"
                  ? "slide-visible max-h-[200px] mt-4"
                  : "slide-hidden-up max-h-0"
              }`}
            >
              <div className="flex items-center gap-3">
                <label className="text-foreground whitespace-nowrap">
                  {assetType === "채권" ? "채권 유형" : "산업/섹터 선택"}
                </label>

                <Select 
                  value={selectedSector} 
                  onChange={(v) => { 
                    setSelectedSector(v); 
                    setSelectedStock("");
                    setTimeout(() => {
                      stockSelectRef.current?.scrollIntoView({
                        behavior: 'smooth',
                        block: 'center',
                        inline: 'nearest'
                      });
                    }, 300);
                  }}
                  placeholder={assetType === "채권" ? "채권 유형 선택" : "산업/섹터 선택"}
                  style={{ width: 200 }}
                >
                {sectorOptions
                  .filter((s) =>
                    s.stocks.some(
                      (stock: any) =>
                        stock.asset_type === getCurrentAssetTypeCode()
                    )
                  )
                  .map((s) => (
                    <Select.Option key={s.label} value={s.label}>
                      {s.label}
                    </Select.Option>
                  ))}
              </Select>
              </div>
            </div>
          )}

          {/* 종목 선택 */}
          {selectedSector && (
            <div
              ref={stockSelectRef}
              className={`slide-transition ${
                selectedSector
                  ? "slide-visible max-h-[200px] mt-3"
                  : "slide-hidden-up max-h-0"
              }`}
            >
              <div className="flex items-center gap-3">
                <label className="text-foreground whitespace-nowrap">
                  {assetType === "채권" ? "채권 선택" : "종목 선택"}
                </label>
                {error.selectedStock && (
                  <span
                    ref={(el) => { errorRefs.current['selectedStock'] = el; }}
                    className="text-sm text-status-danger"
                  >
                    {error.selectedStock}
                  </span>
                )}
                <Select 
                  value={selectedStock} 
                  onChange={(stockCode) => {
                    handleSelectStock(stockCode);
                    setTimeout(() => {
                      quantityInputRefWrapper.current?.scrollIntoView({
                        behavior: 'smooth',
                        block: 'center',
                        inline: 'nearest'
                      });
                    }, 300);
                  }}
                placeholder={assetType === "채권" ? "채권 상품 선택" : "종목 선택"}
                style={{ width: 200 }}
              >
                {sectorOptions
                  .find((s) => s.label === selectedSector)
                  ?.stocks.filter(
                    (stock: any) =>
                      stock.asset_type === getCurrentAssetTypeCode()
                  )
                  .map((stock) => (
                    <Select.Option key={stock.asset_code} value={stock.asset_code}>
                      {stock.asset_name}
                    </Select.Option>
                  ))}
              </Select>
              </div>
            </div>
          )}

          {/* 가격 정보 */}
          {currentPrice && selectedStock && (
            <div
              className={`slide-transition ${
                currentPrice && selectedStock
                  ? "slide-visible max-h-[50px] mt-2"
                  : "slide-hidden-up max-h-0"
              }`}
            >
              <p className="text-sm text-muted-foreground">
                현재 시장가: ₩ {currentPrice.toLocaleString("ko-KR")}
              </p>
            </div>
          )}

          {/* 수량 + 가격 입력 */}
          {selectedStock && (
            <div
              ref={quantityInputRefWrapper}
              className={`slide-transition ${
                selectedStock
                  ? "slide-visible max-h-[2000px] mt-3"
                  : "slide-hidden-up max-h-0"
              }`}
            >
              <div className="flex items-center justify-between">
                <label className="text-foreground">수량</label>
                {error.quantity && (
                  <span
                    ref={(el) => { errorRefs.current['quantity'] = el; }}
                    className="text-sm text-status-danger ml-2"
                  >
                    {error.quantity}
                  </span>
                )}
              </div>

              <InputSearch
                ref={quantityInputRef}
                value={quantity ? parseFloat(quantity).toLocaleString() : ""}
                onChange={(e) => {
                  const filtered = e.target.value.replace(/[^0-9]/g, "").replace(/^0+/, "");
                  // 🔥 최대 15자리로 제한
                  if (filtered.length <= 15) {
                    setQuantity(filtered);
                    if (filtered.length > 0 && parseFloat(filtered) < 1) {
                      setError({ quantity: "1 이상의 숫자를 입력하세요!" });
                    } else {
                      setError((prev) => {
                        const newError = { ...prev };
                        delete newError.quantity;
                        return newError;
                      });
                    }
                  }
                }}
                onSearch={(value, e) => {
                  // value는 포맷팅된 값이므로 숫자만 추출
                  const numericValue = value.replace(/[^0-9]/g, "");
                  if (numericValue && parseFloat(numericValue) > 0) {
                    setQuantity(numericValue);
                    handleQuantityConfirm();
                  }
                  // 포커스 해제
                  if (quantityInputRef.current) {
                    quantityInputRef.current.blur();
                  }
                }}
                placeholder="수량을 입력하세요."
                enterButton={<Check className="h-4 w-4" />}
              />
              <p className="text-xs text-muted-foreground mt-1">
                * 최대 15자리까지 입력 가능합니다
              </p>

              {/* 가격 직접 입력 여부 */}
              <div className="flex items-center space-x-2 mt-3">
                <Checkbox
                  id="customPrice"
                  checked={useCustomPrice}
                  onChange={(e) => {
                    const isChecked = e.target.checked;
                    setUseCustomPrice(isChecked);

                    if (isChecked && currentPrice !== null) {
                      setCustomPrice(currentPrice.toString());
                      previousCustomPrice.current = currentPrice.toString();
                      // 금액 수정 입력창으로 스크롤 (Ant Design Input은 내부 구조가 다르므로 wrapper 사용)
                      setTimeout(() => {
                        // customPriceInputRef의 부모 div를 찾아서 스크롤
                        const inputElement = customPriceInputRef.current;
                        if (inputElement) {
                          const wrapper = inputElement.closest('div');
                          wrapper?.scrollIntoView({
                            behavior: 'smooth',
                            block: 'center',
                            inline: 'nearest'
                          });
                        }
                      }, 300);
                    } else {
                      setCustomPrice("");
                    }
                  }}
                />
                <label
                  htmlFor="customPrice"
                  className="text-sm text-foreground cursor-pointer"
                >
                  가격 직접 입력
                </label>
              </div>

              {useCustomPrice && (
                <>
                  <div className="flex items-center justify-between mt-3">
                    <label className="text-foreground">금액 수정</label>
                    {error.customPrice && (
                      <span
                        ref={(el) => { errorRefs.current['customPrice'] = el; }}
                        className="text-sm text-status-danger ml-2"
                      >
                        {error.customPrice}
                      </span>
                    )}
                  </div>
                  <InputSearch
                    ref={customPriceInputRef}
                    value={customPrice ? parseFloat(customPrice).toLocaleString() : ""}
                    onChange={(e) => {
                      const filtered = e.target.value.replace(/[^0-9]/g, "").replace(/^0+/, "");
                      // 🔥 최대 15자리로 제한
                      if (filtered.length <= 15) {
                        setCustomPrice(filtered);
                        if (filtered.length > 0 && parseFloat(filtered) < 1) {
                          setError({ customPrice: "1 이상의 숫자를 입력하세요!" });
                        }
                      }
                    }}
                    onFocus={() => {
                      // 포커스 시 현재 값을 이전 값으로 저장
                      previousCustomPrice.current = customPrice;
                    }}
                    onSearch={() => {
                      setError({});
                      const finalPrice = parseFloat(customPrice.replace(/[^0-9]/g, "")) || 0;
                      const qty = parseFloat(quantity.replace(/[^0-9]/g, "")) || 0;
                      const calculatedTotal = finalPrice * qty;
                      
                      if (!customPrice || finalPrice <= 0) {
                        setError({ customPrice: "정확한 가격을 입력해주세요!" });
                        return;
                      }
                      
                      // 예산 초과 체크
                      if (calculatedTotal > remainingBudget) {
                        setError({ global: "예산을 초과했습니다!" });
                        return;
                      }
                      
                      previousCustomPrice.current = customPrice;
                      // 포커스 해제
                      if (customPriceInputRef.current?.input) {
                        customPriceInputRef.current.input.blur();
                      }
                    }}
                    placeholder="금액을 수정하세요."
                    enterButton={<Check className="h-4 w-4" />}
                    />
                  <p className="text-xs text-muted-foreground mt-1">
                    * 최대 15자리까지 입력 가능합니다
                  </p>
                </>
              )}

              {/* 총액 */}
              <div className="p-4 bg-accent rounded-2xl mt-4">
                <div className="flex justify-between items-center mb-1">
                  <div className="flex items-center gap-2">
                    <Calculator className="h-5 w-5 text-wj-blue" />
                    <span className="text-sm text-muted-foreground">
                      예상 투자 금액
                    </span>
                  </div>

                  <span className="text-wj-blue font-medium">
                    ₩{totalAmount.toLocaleString("ko-KR")}
                  </span>
                </div>
                <div className="text-right">
                  <span className={`text-xs ${
                    remainingBudget < totalAmount 
                      ? "text-status-danger" 
                      : "text-wj-green"
                  }`}>
                    남은 금액: ₩{remainingBudget.toLocaleString("ko-KR")}
                  </span>
                </div>
              </div>

              <Button
                className="w-full mt-4 h-12 btn-primary"
                onClick={handleAddAsset}
              >
                추가
              </Button>
            </div>
          )}
        </>
      )}

      {/* ========================== */}
      {/*           현금 입력        */}
      {/* ========================== */}
      {assetType === "현금" && (
        <>
          {/* 현금 자산 이름 입력 */}
          <div className="transition-all duration-500 ease-in-out opacity-100 max-h-[100px] translate-y-0 mt-2">
            <div className="flex items-center justify-between">
              <label className="text-foreground">자산 이름</label>
              {error.cashName && (
                <span
                  ref={(el) => { errorRefs.current['cashName'] = el; }}
                  className="text-sm text-status-danger ml-2"
                >
                  {error.cashName}
                </span>
              )}
            </div>

            <InputSearch
              value={cashName}
              onChange={(e) => {
                const v = e.target.value.slice(0, 20);
                setCashName(v);
              }}
              onFocus={() => {
                // 포커스 시 현재 값을 이전 값으로 저장
                previousCashName.current = cashName;
              }}
              onSearch={() => {
                if (cashName.trim()) {
                  previousCashName.current = cashName;
                  setCashNameConfirmed(true);
                  setTimeout(() => {
                    cashAmountRef.current?.scrollIntoView({
                      behavior: 'smooth',
                      block: 'center',
                      inline: 'nearest'
                    });
                  }, 300);
                }
              }}
              placeholder="예: 용돈, 비상금 등"
              enterButton={<Check className="h-4 w-4" />}
              className="mt-2"
            />
          </div>

          {/* 현금 금액 입력 - 이름 확인 후 표시 */}
          {cashNameConfirmed && (
            <div
              ref={cashAmountRef}
              className={`slide-transition ${
                cashNameConfirmed
                  ? "slide-visible max-h-[300px] mt-4"
                  : "slide-hidden-up max-h-0"
              }`}
            >
              <div className="flex items-center justify-between">
                <label className="text-foreground">금액 (₩)</label>
                {error.cashAmount && (
                  <span
                    ref={(el) => { errorRefs.current['cashAmount'] = el; }}
                    className="text-sm text-status-danger ml-2"
                  >
                    {error.cashAmount}
                  </span>
                )}
              </div>

              <InputSearch
                value={cashAmount ? parseFloat(cashAmount).toLocaleString() : ""}
                onChange={(e) => {
                  const filtered = e.target.value.replace(/[^0-9]/g, "").replace(/^0+/, "");
                  // 🔥 최대 15자리로 제한
                  if (filtered.length <= 15) {
                    setCashAmount(filtered);
                    if (filtered.length > 0 && parseFloat(filtered) < 1) {
                      setError({ cashAmount: "1 이상의 숫자를 입력하세요!" });
                    }
                  }
                }}
                onFocus={() => {
                  // 포커스 시 현재 값을 이전 값으로 저장
                  previousCashAmount.current = cashAmount;
                }}
                onSearch={(value, e) => {
                  if (cashAmount && parseFloat(cashAmount) > 0) {
                    previousCashAmount.current = cashAmount;
                    handleAddCash();
                  }
                  // 포커스 해제
                  if (e?.currentTarget) {
                    e.currentTarget.blur();
                  }
                }}
                placeholder="금액을 입력하세요."
                enterButton={<Check className="h-4 w-4" />}
                className="mt-2"
              />
              <p className="text-xs text-muted-foreground mt-1">
                * 최대 15자리까지 입력 가능합니다
              </p>

              <Button
                className="w-full mt-4 h-12 btn-primary"
                onClick={handleAddCash}
              >
                추가
              </Button>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
