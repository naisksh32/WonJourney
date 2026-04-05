from airflow import DAG
import pendulum
from datetime import datetime, timedelta
from airflow.decorators import dag, task, task_group
from airflow.providers.mysql.hooks.mysql import MySqlHook

# --- [플러그인 함수 임포트] ---
from news_curating import naver_to_BS_article
from news_curating import random_fit
from news_curating import connect_DB
from news_curating.api_client import ModelClient

local_tz = pendulum.timezone("Asia/Seoul")

default_args = {
    'owner': 'airflow',
    'retries': 2,
    'retry_delay': timedelta(minutes=1),
}

# -----------------------------------------------------------
# [1] DB에서 200개 기업 정보 가져오기 (Task)
# -----------------------------------------------------------
@task(task_id="fetch_keywords_from_db")
def fetch_keywords():
    """
    DB의 target_keywords 테이블에서 활성화된 모든 기업 정보를 가져옵니다.
    """
    
    mysql_hook = MySqlHook(mysql_conn_id='conn_db_fisa')
    connection = mysql_hook.get_conn()

    try:
        # 3. connect_DB의 함수 호출 (SQL 실행만 담당)
        # connect_DB.get_keyword는 연결을 닫지 않고 데이터만 반환해야 합니다.
        company_list = connect_DB.get_keyword(connection)
        
        print(f"✅ 반환된 기업 리스트 예시: {company_list[:3]}...")
        return company_list

    except Exception as e:
        print(f"🚨 태스크 실행 중 에러 발생: {e}")
        raise e
        
    finally:
        # 5. 연결 종료는 여기서! (Opened here, Closed here)
        connection.close()
        print("🔒 DB 연결 종료")

# -----------------------------------------------------------
# [2] 공통 헤더 로드 (Task)
# -----------------------------------------------------------
@task(task_id="load_headers")
def task_load_headers():
    return naver_to_BS_article.load_info()


# -----------------------------------------------------------
# [3] 개별 기업 처리 파이프라인 (TaskGroup)
# -----------------------------------------------------------
@task_group(group_id="process_company_pipeline")
def process_company_pipeline(headers, company_name: str):
    
    keyword = company_name

    # --- 내부 태스크 ---
    @task(task_id="use_naver_API")
    def task_collect_links(k, headers):
        print(f"--- [{k}] 링크 수집 ---")
        return naver_to_BS_article.collect_link_with_naver_API(k, headers)

    @task(task_id="news_crawling")
    def task_crawl_articles(links):
        print(f"--- 크롤링 시작 ---")
        return naver_to_BS_article.news_crawling(links)

    @task(task_id="make_structured_summary")
    def task_make_summary(articles):
        print(f"--- [모델 서버] 요약 요청 ---")
        # 200개 기업이면 요청량이 많으니 타임아웃 주의 (ModelClient 확인)
        return ModelClient.run_structured_summary(articles)

    @task(task_id="save_to_sql")
    def task_save_sql(articles, keyword):
        print(f"--- DB 적재 ({keyword}) ---")
        mysql_hook = MySqlHook(mysql_conn_id='conn_db_fisa')
        connection = mysql_hook.get_conn()
        try:
            connect_DB.news_to_save_SQL(connection, articles, keyword)
        finally:
            connection.close()
            
    @task(task_id="save_file")
    def task_save_file(articles, k):
        print(f"--- 파일 저장 ({k}) ---")
        if hasattr(random_fit, 'cluster_save_to_json'):
            random_fit.cluster_save_to_json(articles, k)
        else:
            random_fit.cluster_save_data(articles, k)

    # --- 흐름 연결 ---
    links = task_collect_links(keyword, headers)
    raw_articles = task_crawl_articles(links)
    structured = task_make_summary(raw_articles)
    
    task_save_sql(structured, keyword)
    task_save_file(structured, keyword)


# -----------------------------------------------------------
# [4] 메인 DAG
# -----------------------------------------------------------
@dag(
    dag_id='news_curating_db_driven_DAG',
    default_args=default_args,
    start_date=datetime(2024, 11, 24, tzinfo=local_tz),
    schedule="0 9 * * *", 
    catchup=False,
    tags=['news', 'db_driven'],
    max_active_tasks=5
)
def news_pipeline():
    
    # 1. 헤더 로드 (1회)
    common_headers = task_load_headers()

    companies_list = fetch_keywords()

    # 3. 동적 매핑 (문자열 리스트를 company_name 인자로 분배)
    process_company_pipeline.partial(headers=common_headers).expand(company_name=companies_list)

news_pipeline()