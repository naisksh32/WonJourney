# MCP Server Dockerfile

FROM python:3.10-slim

WORKDIR /app

# 시스템 패키지 설치
RUN apt-get update && apt-get install -y \
    git curl build-essential \
    && rm -rf /var/lib/apt/lists/*

# PyTorch CPU 버전 설치
RUN pip install --no-cache-dir torch>=2.6.0 torchvision torchaudio

# 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 소스 코드 복사
COPY . .

# 재무 데이터 마운트 포인트 (docker-compose에서 마운트)
VOLUME ["/data/processed_data"]

# model 서버의 인덱스 공유 (docker-compose에서 마운트)
VOLUME ["/app/model_data"]

EXPOSE 8090

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8090", "--workers", "1"]
