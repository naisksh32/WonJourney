import { useState, useEffect, useRef } from "react";
import { Modal, Button, Input, Form } from "antd";
import { PortfolioAsset } from "@/features/portfolio/types/portfolio";

interface EditAssetDialogProps {
  asset: PortfolioAsset;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSave: (asset: PortfolioAsset) => void;

  // ⭐ 예산 초과 체크용
  remainingBudget: number;
  
  // ⭐ 현금 이름 중복 체크용
  existingAssets: PortfolioAsset[];
}

// 입력 처리 + 음수 방지 + 숫자만 허용
const useInputHandler = (
  formData: any,
  setFormData: Function,
  error: any,
  setError: Function
) => {
  return (key: keyof typeof formData, value: string) => {
    let finalValue = value;

    if (["quantity", "purchase_price", "currentPrice"].includes(key as string)) {
      finalValue = value.replace(/[^0-9]/g, "").replace(/^0+/, "");
      
      // 🔥 최대 15자리로 제한
      if (finalValue.length > 15) {
        return; // 15자리 초과 시 업데이트 하지 않음
      }
      
      // 1 미만 입력 시 에러
      if (finalValue.length > 0 && parseFloat(finalValue) < 1) {
        setError({ [key]: "1 이상의 숫자를 입력하세요!" });
      }
    }

    setFormData({ ...formData, [key]: finalValue });
  };
};

export function EditAssetDialog({
  asset,
  open,
  onOpenChange,
  onSave,
  remainingBudget,
  existingAssets,
}: EditAssetDialogProps) {
  // ⛔ 컴포넌트 내부에 위치해야 정상작동
  const [error, setError] = useState<{
    asset_name?: string;
    quantity?: string;
    purchase_price?: string;
  }>({});

  const errorRefs = useRef<{ [key: string]: HTMLSpanElement | null }>({});

  const [formData, setFormData] = useState({
    asset_name: asset.asset_name,
    asset_type: asset.asset_type,
    quantity: asset.quantity.toString(),
    purchase_price: asset.purchase_price.toString(),
    purchased_at: asset.purchased_at ?? "",
  });

  const handleInputChange = useInputHandler(
    formData,
    setFormData,
    error,
    setError
  );

  // 🔥 Dialog가 열릴 때마다 초기화
  useEffect(() => {
    if (open) {
      setFormData({
        asset_name: asset.asset_name,
        asset_type: asset.asset_type,
        quantity: asset.quantity.toString(),
        purchase_price: asset.purchase_price.toString(),
        purchased_at: asset.purchased_at ?? "",
      });

      setError({});
    }
  }, [asset, open]);

  // 🔥 에러 발생 시 자동 스크롤
  useEffect(() => {
    const errorKey = Object.keys(error).find(key => error[key as keyof typeof error]);
    if (errorKey && errorRefs.current[errorKey]) {
      errorRefs.current[errorKey]?.scrollIntoView({ 
        behavior: 'smooth', 
        block: 'center' 
      });
    }
  }, [error]);

  // -------------------------
  // 저장 처리 + 예산 검증
  // -------------------------
  const submit = () => {
    const newErrors: any = {};

    // 여러 필드가 비어있으면 통합 메시지
    if (asset.asset_type === "CH") {
      // 현금: 자산명과 매입가
      if (!formData.asset_name.trim() && !formData.purchase_price.trim()) {
        return setError({ purchase_price: "자산 정보를 입력하세요!" });
      }
    } else {
      // 주식/채권: 수량과 매입가
      if (!formData.quantity.trim() && !formData.purchase_price.trim()) {
        return setError({ purchase_price: "자산 정보를 입력하세요!" });
      }
    }

    // 🔸 자산명 체크 — 현금(CH)만 적용
    if (asset.asset_type === "CH" && !formData.asset_name.trim()) {
      newErrors.asset_name = "자산명을 입력해주세요!";
    }

    // 🔸 매입가 입력 체크
    if (!formData.purchase_price.trim()) {
      newErrors.purchase_price = "매입가를 입력해주세요!";
    }

    // 🔸 현금 이외는 수량도 체크
    if (asset.asset_type !== "CH") {
      if (!formData.quantity.trim()) {
        newErrors.quantity = "수량을 입력해주세요!";
      }
    }

    if (Object.keys(newErrors).length > 0) {
      setError(newErrors);
      return;
    }

    const quantity = parseFloat(formData.quantity);
    const purchase_price = parseFloat(formData.purchase_price);

    // 🔸 숫자 유효성 검사
    if (isNaN(purchase_price) || purchase_price <= 0) {
      setError({ purchase_price: "정확한 가격을 입력해주세요!" });
      return;
    }

    if (
      asset.asset_type !== "CH" &&
      (isNaN(quantity) || quantity <= 0)
    ) {
      setError({ quantity: "정확한 수량을 입력해주세요!" });
      return;
    }

    // 🔥 현금(CH) 처리
    let finalQuantity = quantity;
    let totalAmount = quantity * purchase_price;

    if (asset.asset_type === "CH") {
      finalQuantity = 1;
      totalAmount = purchase_price;
    }

    // 🔥 현금 자산 이름 중복 체크
    if (asset.asset_type === "CH" && formData.asset_name.trim()) {
      const isDuplicate = existingAssets.some(
        a => a.id !== asset.id && 
             a.asset_name === formData.asset_name.trim() && 
             a.asset_type === "CH"
      );
      
      if (isDuplicate) {
        const confirmed = window.confirm(
          `"${formData.asset_name}"은(는) 포트폴리오에 존재하는 항목입니다.\n추가하시겠습니까?\n\n확인 시 기존 자산과 합산됩니다.`
        );
        
        if (!confirmed) {
          return; // 취소하면 수정 안 함
        }
        
        // 확인하면 합산 처리
        const existingCash = existingAssets.find(
          a => a.asset_name === formData.asset_name.trim() && a.asset_type === "CH"
        );
        
        if (existingCash) {
          const totalAmount = existingCash.purchase_price + purchase_price;
          const updatedAsset: PortfolioAsset = {
            ...existingCash,
            purchase_price: totalAmount,
            amount: totalAmount,
          };
          
          onSave(updatedAsset);
          onOpenChange(false);
          return;
        }
      }
    }

    // 🔸 예산 초과 체크 (기존 자산 금액을 고려)
    // 수정 시에는 기존 자산의 금액을 빼고 새 금액을 더한 것이 예산을 초과하는지 체크
    const originalAmount = asset.amount;
    const additionalAmount = totalAmount - originalAmount;
    
    if (additionalAmount > remainingBudget) {
      setError({
        purchase_price: "예산을 초과했습니다!",
      });
      return;
    }

    const updatedAsset: PortfolioAsset = {
      ...asset,
      asset_name: formData.asset_name,
      asset_type: formData.asset_type,
      quantity: finalQuantity,
      purchase_price,
      purchased_at: formData.purchased_at,
      amount: totalAmount,
    };

    onSave(updatedAsset);
  };

  return (
    <Modal
      open={open}
      onCancel={() => onOpenChange(false)}
      onOk={submit}
      title="자산 수정"
      okText="저장"
      cancelText="취소"
      width={500}
    >

      <div className="grid gap-4 py-4">
        {/* 자산명 */}
        <div className="grid gap-1">
          <div className="flex items-center justify-between">
            <span className="text-foreground">자산명</span>
            {error.asset_name && (
              <span 
                ref={(el) => { errorRefs.current['asset_name'] = el; }}
                className="text-sm text-status-danger ml-2"
              >
                {error.asset_name}
              </span>
            )}
          </div>

          {asset.asset_type === "CH" ? (
            <Input
              type="text"
              className="rounded-card"
              value={formData.asset_name}
              onChange={(e) =>
                handleInputChange("asset_name", e.target.value)
              }
            />
          ) : (
            <div className="px-3 py-2 rounded-card bg-accent text-muted-foreground select-none">
              {formData.asset_name}
            </div>
          )}
        </div>

        {/* 수량 — 현금(CH)일 때 숨김 */}
        {asset.asset_type !== "CH" && (
          <div className="grid gap-2">
            <div className="flex items-center justify-between">
              <span className="text-foreground">수량</span>
              {error.quantity && (
                <span 
                  ref={(el) => { errorRefs.current['quantity'] = el; }}
                  className="text-sm text-status-danger ml-2"
                >
                  {error.quantity}
                </span>
              )}
            </div>
            <Input
              type="text"
              className="rounded-card"
              value={formData.quantity ? parseFloat(formData.quantity).toLocaleString() : ""}
              onChange={(e) =>
                handleInputChange("quantity", e.target.value)
              }
            />
            <p className="text-xs text-muted-foreground mt-1">
              * 최대 15자리까지 입력 가능합니다
            </p>
          </div>
        )}

        {/* 매입가 */}
        <div className="grid gap-2">
          <div className="flex items-center justify-between">
            <span className="text-foreground">매입가 (₩)</span>
            {error.purchase_price && (
              <span 
                ref={(el) => { errorRefs.current['purchase_price'] = el; }}
                className="text-sm text-status-danger ml-2"
              >
                {error.purchase_price}
              </span>
            )}
          </div>
          <Input
            type="text"
            className="rounded-card"
            value={formData.purchase_price ? parseFloat(formData.purchase_price).toLocaleString() : ""}
            onChange={(e) =>
              handleInputChange("purchase_price", e.target.value)
            }
          />
          <p className="text-xs text-muted-foreground mt-1">
            * 최대 15자리까지 입력 가능합니다
          </p>
        </div>

        {/* 🔥 주식/ETF/채권일 때 총 금액 표시 */}
        {asset.asset_type !== "CH" && (
          <div className="flex-1 p-3 bg-[var(--wj-pastel-blue)] rounded-lg">
            <div className="flex justify-between items-center">
              <span className="text-sm text-muted-foreground">총 금액:</span>
              <span className="text-lg font-semibold text-wj-blue">
                ₩{(
                  (parseFloat(formData.quantity) || 0) * 
                  (parseFloat(formData.purchase_price) || 0)
                ).toLocaleString("ko-KR")}
              </span>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
