"""
LSTM 기반 주식 예측 모듈
12개 피처(OHLCV + 대비율 + 대비부호 + 전일 데이터)를 입력으로
향후 N일 종가 예측
"""
import numpy as np
from typing import List, Dict, Optional

# PyTorch 임포트
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import Dataset, DataLoader
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("[경고] PyTorch가 설치되지 않았습니다. LSTM 예측을 건너뜁니다.")

# sklearn 임포트 (StandardScaler)
try:
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("[경고] scikit-learn이 설치되지 않았습니다. Min-Max 스케일링을 사용합니다.")


# -------------------------
# 기본 LSTM 파라미터
# -------------------------
DEFAULT_LSTM_PARAMS = {
    "hidden_size": 64,
    "num_layers": 2,
    "lookback": 60,
    "learning_rate": 0.001,
    "epochs": 20,
    "batch_size": 32,
    "dropout": 0.2,
}


# -------------------------
# Dataset (12개 feature, multi-step output)
# -------------------------
class MultiFeatureDataset(Dataset):
    def __init__(self, data: np.ndarray, lookback: int, horizon: int, close_idx: int = 3):
        """
        data: (N, feature_count) ndarray
        close_idx: 종가 컬럼 인덱스 (기본 3)
        """
        self.data = data
        self.lookback = lookback
        self.horizon = horizon
        self.close_idx = close_idx

    def __len__(self):
        return len(self.data) - self.lookback - self.horizon

    def __getitem__(self, idx):
        x = self.data[idx : idx + self.lookback]  # (lookback, feature_count)
        y = self.data[idx + self.lookback : idx + self.lookback + self.horizon, self.close_idx]  
        # 종가만 예측
        return torch.FloatTensor(x), torch.FloatTensor(y)


# -------------------------
# LSTM 모델
# -------------------------
class LSTMForecast(nn.Module):
    def __init__(self, input_size=12, hidden_size=64, num_layers=2, dropout=0.2, horizon=90):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            batch_first=True
        )
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, horizon)
        )

    def forward(self, x):
        out, _ = self.lstm(x)
        out = out[:, -1, :]  # 마지막 time-step만 사용
        out = self.fc(out)
        return out  # (batch_size, horizon)


# -------------------------
# normalize / denormalize
# -------------------------
def normalize_multi(data: np.ndarray):
    """
    data: (N, 8)
    return: normalized_data, scaler
    """
    scaler = StandardScaler()
    normalized = scaler.fit_transform(data)
    return normalized, scaler


def denormalize_close(pred_scaled: np.ndarray, scaler: StandardScaler, close_idx: int = 3):
    """
    pred_scaled: 스케일된 종가 예측값 (n_predictions,)
    scaler: StandardScaler
    close_idx: 종가 컬럼 인덱스 (기본 3)
    """
    mean = scaler.mean_[close_idx]  # 종가 컬럼
    std = scaler.scale_[close_idx]
    return pred_scaled * std + mean


# -------------------------
# 예측 함수
# -------------------------
def predict_with_lstm_multi(
    history_list: List[Dict[str, float]],
    n_predictions: int,
    params: Optional[Dict] = None,
    seed: int = 42
):
    """
    history_list: [{feature_dict}, ...] (8개 피처 또는 value만)
    n_predictions: 예측할 일수 (예: 90)
    
    Note: 다중 피처가 없으면 value만 사용하여 단일 피처로 예측
    """
    if not TORCH_AVAILABLE:
        # value 또는 bstp_nmix_prpr 중 사용 가능한 것 사용
        if history_list:
            last_value = history_list[-1].get("bstp_nmix_prpr") or history_list[-1].get("value", 100.0)
        else:
            last_value = 100.0
        return [last_value] * n_predictions
    
    # 다중 피처가 있는지 확인
    has_multi_features = any("bstp_nmix_oprc" in item for item in history_list)
    
    if not has_multi_features:
        # 단일 피처만 있는 경우: value만 사용하여 단순 예측 (한 번에 모든 예측)
        values = np.array([item.get("value", 100.0) for item in history_list], dtype=np.float32)
        if len(values) < 30:
            return [values[-1]] * n_predictions
        
        # 단순 추세 예측 (한 번에 모든 날짜 계산)
        recent_trend = np.mean(np.diff(values[-30:])) if len(values) >= 30 else 0
        last_value = values[-1]
        
        # 한 번에 모든 예측값 생성 (벡터화)
        days = np.arange(1, n_predictions + 1, dtype=np.float32)
        predictions = last_value + recent_trend * days
        
        # 변동성 추가
        if len(values) >= 10:
            volatility = np.std(np.diff(values[-30:])) * 0.3
            np.random.seed(seed)
            noise = np.random.normal(0, volatility, n_predictions)
            predictions = predictions + noise
        
        # numpy 타입을 Python 기본 타입으로 변환 (JSON 직렬화를 위해)
        return [float(x) for x in predictions.tolist()]

    if params is None:
        params = DEFAULT_LSTM_PARAMS.copy()

    lookback = params.get("lookback", 60)
    hidden = params.get("hidden_size", 64)
    layers = params.get("num_layers", 2)
    lr = params.get("learning_rate", 0.001)
    epochs = params.get("epochs", 20)
    batch_size = params.get("batch_size", 32)
    dropout = params.get("dropout", 0.2)

    # -------------------------
    # 1) Data → (N, 12) ndarray
    # -------------------------
    # 필수 8개 피처 + 옵션 4개 피처
    feature_keys = [
        "stck_oprc",        # 시가 (index 0)
        "stck_hgpr",        # 고가 (index 1)
        "stck_lwpr",        # 저가 (index 2)
        "stck_clpr",        # 종가 (index 3) - 예측 대상
        "acml_vol",         # 누적 거래량 (index 4)
        "acml_tr_pbmn",     # 누적 거래대금 (index 5)
        "prdy_ctrt",        # 전일 대비율 (%) (index 6)
        "prdy_vrss_sign",   # 전일 대비부호 (+1/-1) (index 7)
        "prdy_vol",         # 전일 거래량 (index 8) - 옵션
        "stck_prdy_oprc",   # 전일 시가 (index 9) - 옵션
        "stck_prdy_hgpr",   # 전일 최고가 (index 10) - 옵션
        "stck_prdy_lwpr",   # 전일 최저가 (index 11) - 옵션
    ]
    
    # 호환성을 위한 필드명 매핑 (코스피200 필드명도 지원)
    processed_list = []
    for item in history_list:
        processed_item = {}
        # 개별 주식 필드명 우선, 없으면 코스피200 필드명 사용
        processed_item["stck_oprc"] = item.get("stck_oprc") or item.get("bstp_nmix_oprc", 0)
        processed_item["stck_hgpr"] = item.get("stck_hgpr") or item.get("bstp_nmix_hgpr", 0)
        processed_item["stck_lwpr"] = item.get("stck_lwpr") or item.get("bstp_nmix_lwpr", 0)
        processed_item["stck_clpr"] = item.get("stck_clpr") or item.get("bstp_nmix_prpr") or item.get("close", 0)
        processed_item["acml_vol"] = item.get("acml_vol", 0)
        processed_item["acml_tr_pbmn"] = item.get("acml_tr_pbmn", 0)
        processed_item["prdy_ctrt"] = item.get("prdy_ctrt") or item.get("bstp_nmix_prdy_ctrt", 0)
        
        # prdy_vrss_sign 처리 (이미 숫자일 수도 있음)
        sign = item.get("prdy_vrss_sign")
        if isinstance(sign, (int, float)):
            processed_item["prdy_vrss_sign"] = float(sign)
        elif sign == "+":
            processed_item["prdy_vrss_sign"] = 1.0
        elif sign == "-":
            processed_item["prdy_vrss_sign"] = -1.0
        else:
            processed_item["prdy_vrss_sign"] = 1.0
        
        # 옵션 필드
        processed_item["prdy_vol"] = item.get("prdy_vol", 0)
        processed_item["stck_prdy_oprc"] = item.get("stck_prdy_oprc", 0)
        processed_item["stck_prdy_hgpr"] = item.get("stck_prdy_hgpr", 0)
        processed_item["stck_prdy_lwpr"] = item.get("stck_prdy_lwpr", 0)
        
        processed_list.append(processed_item)
    
    values = np.array([[item[k] for k in feature_keys] for item in processed_list], dtype=np.float32)
    close_idx = 3  # 종가 인덱스

    if len(values) < lookback + 1:
        return [values[-1, close_idx]] * n_predictions  # 종가만 반복

    # -------------------------
    # 2) Normalize
    # -------------------------
    normalized, scaler = normalize_multi(values)

    # -------------------------
    # 3) Dataset / DataLoader
    # -------------------------
    dataset = MultiFeatureDataset(normalized, lookback, n_predictions, close_idx=close_idx)
    dataloader = DataLoader(dataset, batch_size=min(batch_size, len(dataset)), shuffle=True)

    # -------------------------
    # 4) Model
    # -------------------------
    device = "cuda" if torch.cuda.is_available() else "cpu"
    feature_count = values.shape[1]  # 실제 피처 개수 (12개 또는 8개)
    model = LSTMForecast(
        input_size=feature_count,
        hidden_size=hidden,
        num_layers=layers,
        dropout=dropout,
        horizon=n_predictions
    ).to(device)

    optimizer = optim.Adam(model.parameters(), lr=lr)
    criterion = nn.MSELoss()

    # -------------------------
    # 5) Training
    # -------------------------
    for epoch in range(epochs):
        model.train()
        total_loss = 0
        for batch_x, batch_y in dataloader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            optimizer.zero_grad()
            output = model(batch_x)
            loss = criterion(output, batch_y)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        # print(f"Epoch {epoch+1}/{epochs}, Loss={total_loss/len(dataloader):.6f}")

    # -------------------------
    # 6) Forecasting
    # -------------------------
    model.eval()
    last_seq = normalized[-lookback:]
    with torch.no_grad():
        x = torch.FloatTensor(last_seq).unsqueeze(0).to(device)  # (1, lookback, 8)
        pred_scaled = model(x).cpu().numpy()[0]

    # -------------------------
    # 7) Denormalize
    # -------------------------
    future_close = denormalize_close(pred_scaled, scaler, close_idx=close_idx)
    
    # 변동성 추가 (과거 데이터의 변동성 기반)
    if len(values) >= 10:
        # 종가의 변동성 계산
        close_prices = values[:, close_idx]  # 종가 컬럼
        volatility = np.std(np.diff(close_prices[-30:])) * 0.3  # 30% 수준
        np.random.seed(seed)
        noise = np.random.normal(0, volatility, len(future_close))
        future_close = future_close + noise
    
    # numpy 타입을 Python 기본 타입으로 변환 (JSON 직렬화를 위해)
    return [float(x) for x in future_close.tolist()]
