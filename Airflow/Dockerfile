# 1. Airflow 공식 안정 버전을 기반으로 시작합니다.
FROM apache/airflow:3.0.6

# 2. 'root' 사용자로 전환하여 시스템 패키지(Java)를 설치합니다.
USER root

# 3. (konlpy 설치용) Java(JDK)를 먼저 설치합니다.
RUN apt-get update \
    && apt-get install -y default-jdk \
    && apt-get clean

# 4. 파일들을 먼저 복사하고 권한을 airflow 유저에게 부여합니다.
COPY requirements.txt /requirements.txt
COPY ./dags /opt/airflow/dags
COPY ./plugins /opt/airflow/plugins
RUN chown -R airflow:root /opt/airflow/dags \
    && chown -R airflow:root /opt/airflow/plugins \
    && chown airflow:root /requirements.txt

# 5. (보안) 'airflow' 사용자로 전환합니다.
USER airflow

# 6. 'airflow' 유저로 pip 라이브러리를 설치합니다.
RUN pip install --no-cache-dir -r /requirements.txt