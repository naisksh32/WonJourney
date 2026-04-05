# 1. 베이스 이미지
FROM python:3.11-slim

# 2. 작업 디렉토리
WORKDIR /app

# 3. 시스템 패키지 설치
RUN apt-get update && apt-get install -y \
    git curl build-essential \
    && rm -rf /var/lib/apt/lists/*


# 4. [중요] PyTorch CPU 버전 먼저 설치 (순서 변경됨!)
# requirements.txt 설치 전에 CPU 버전을 먼저 깔아야 GPU 버전이 중복 설치되는 것을 막습니다.
# 버전은 호환성을 위해 명시하지 않거나, 안정적인 버전(예: 2.2.0 등)을 확인 후 적으세요.
RUN pip install --no-cache-dir torch>=2.6.0 torchvision torchaudio


# 5. 나머지 의존성 설치
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt


# 6. 소스 코드 복사
COPY . .

# 7. 실행
EXPOSE 5001
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "5001", "--workers", "1"]