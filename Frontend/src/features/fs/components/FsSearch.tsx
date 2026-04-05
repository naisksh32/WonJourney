import { useState, useEffect, useRef } from "react";
import { AutoComplete } from "antd";
import type { AutoCompleteProps } from "antd";
import { FsSearchAsset } from "../types/fs"; // fs/types/fs.ts 임포트

interface FsSearchProps {
  onStockSelect: (stock: FsSearchAsset) => void;
  currentStockName: string | null; 
}

export function FsSearch({ onStockSelect, currentStockName }: FsSearchProps) {
  const [searchTerm, setSearchTerm] = useState(currentStockName || "");
  const [options, setOptions] = useState<AutoCompleteProps['options']>([]);
  const debounceTimerRef = useRef<NodeJS.Timeout | null>(null);

  // currentStockName prop이 변경되면 searchTerm 업데이트
  useEffect(() => {
    if (currentStockName) {
      setSearchTerm(currentStockName);
    }
  }, [currentStockName]);

  // 💡 디바운싱 로직: 300ms 입력 대기 후 API 호출
  const handleSearch = (value: string) => {
    setSearchTerm(value);

    // 이전 타이머 취소
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    if (value.length < 2) {
      setOptions([]);
      return;
    }

    // 새로운 타이머 설정
    debounceTimerRef.current = setTimeout(async () => {
      try {
        // 백엔드 API 호출: GET /api/v1/fs/search?term=...
        const res = await fetch(
          `http://localhost:8000/api/v1/fs/search?term=${value}`
        );
        const data = await res.json();
        const results = data.data || data;
        
        // AutoComplete 옵션 형식으로 변환
        const autocompleteOptions = results.map((stock: FsSearchAsset) => ({
          value: stock.name,
          label: (
            <div className="flex justify-between items-center">
              <span className="font-medium">{stock.name}</span>
              <span className="text-gray-500 text-sm ml-4">{stock.dart_no}</span>
            </div>
          ),
          stock: stock, // 원본 데이터 저장
        }));
        
        setOptions(autocompleteOptions);
      } catch (err) {
        console.error("종목 검색 실패", err);
        setOptions([]);
      }
    }, 300);
  };

  const handleSelect = (value: string, option: any) => {
    const selectedStock = option.stock as FsSearchAsset;
    onStockSelect(selectedStock);
    setSearchTerm(selectedStock.name);
    setOptions([]);
  };

  return (
    <AutoComplete
      value={searchTerm}
      options={options}
      onSearch={handleSearch}
      onSelect={handleSelect}
      placeholder="종목명을 입력하세요 (예: 삼성전자)"
      style={{ width: '100%' }}
      size="large"
      className="w-full"
      filterOption={false} // 서버 사이드 검색이므로 클라이언트 필터링 비활성화
    />
  );
}