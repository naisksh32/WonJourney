import json
import logging

# file_path = r'C:\ITStudy\101_TeamProject\FISA_Conclave\airflow\data\news\2025-11-19\반도체_Article_2025-11-19.json'

# try:
#     with open(file_path, 'r', encoding='utf-8') as f:
#         json_data = json.load(f)

# except FileNotFoundError:
#     print(f"파일을 찾을 수 없습니다: {file_path}")
#     exit()

# db = pymysql.connect(
#     user = 'fisaai',
#     passwd = 'Woorifisa5!',
#     host = '118.67.131.22',
#     port = 3306,
#     db = 'fisa05-conclave'
# )

# 로거 설정
logger = logging.getLogger("airflow.task")

def get_keyword(connection) -> list[dict]:
    """
    DB의 asset_info 테이블에서 asset_type이 'ST'인 기업명(asset_name)을 가져옵니다.
    """
    print(f"🔎 검색 대상: asset_info (Type: ST)")

    try:
        # 직접 SQL 쿼리 실행
        # 200개의 기업 이름(asset_name)을 가져옵니다.
        sql = "SELECT asset_name FROM asset_info WHERE asset_type='ST'"
        
        with connection.cursor() as cursor:
            cursor.execute(sql)
            records = cursor.fetchall()
            
        # 결과를 파이프라인이 기대하는 딕셔너리 리스트 형태로 변환
        # theme 정보는 쿼리에 없으므로 'Stock'으로 통일합니다.
        keywords_list = [row[0] for row in records]
        
        print(f"✅ DB 조회 완료: 총 {len(keywords_list)}개의 기업을 가져왔습니다.")
        return keywords_list

    except Exception as e:
        print(f"🚨 DB 조회 실패: {e}")
        raise e



def news_to_save_SQL(connection, articles: dict[str, any], search_keyword:str):
    '''
    요약된 기사들을 분야별로 나누어서 SQL에 저장

    Args:
        connection: pymysql connection 객체 (외부에서 연결해서 넘겨줌)
        articles: dict[str, any]: 요약된 기사
        keyword: 수집된 기사의 핵심 단어(산업군)

    주어진 SQL DB에 적재
    '''

    # 4. SQL 쿼리 작성 (컬럼 순서 주의!)
    sql = """
    INSERT INTO news (
        keyword, news, title, body, url, 
        summary, background, thinking_about,
        question, answer, commentary
    ) VALUES (%s, %s, %s, 
    %s, %s, %s, %s, 
    %s, %s, %s, %s)
    """

    try:
        with connection.cursor() as cursor:
            
            count = 0    
    
            for article in articles:
                # JSON 타입 컬럼을 위한 문자열 변환
                full_json_str = json.dumps(article, ensure_ascii=False)

                # 튜플 생성
                val = (
                    search_keyword,
                    full_json_str,   # news 컬럼 (JSON 타입)에 들어갈 문자열
                    article.get('title', ''),
                    article.get('body', ''),
                    article.get('url', ''),
                    article.get('summary', ''),
                    article.get('background', ''),
                    article.get('thinking_about', ''),
                    article.get('question', ''),
                    article.get('answer', ''),
                    article.get('commentary', '')
                )

                # 5. 쿼리 실행
                cursor.execute(sql, val)
                count += 1

            # 6. 커밋 (매우 중요! 이거 안 하면 DB에 반영 안 됨)
            connection.commit()
            print(f"총 {count}건의 데이터가 저장되었습니다.")
    
    
    except Exception as e:
        print(f"에러 발생: {e}")
        connection.rollback() # 에러 나면 되돌리기
        raise e
