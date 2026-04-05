import json
import os
from collections import defaultdict
import random
from datetime import date


def cluster_random_fit(articles:list[dict[str, any]]) -> list[dict[str, any]]:
    '''
    클러스터링 된 기사들을 조합하여 가장 많은 요소들을 보유한 Top5의 클러스터 그룹에 대하여 각각 1개씩 기사를 뽑음
    '''

    clusters = defaultdict(list)

    print("🔄 'cluster_id'를 기준으로 기사를 다시 그룹화합니다...")
    for article in articles:
        cluster_id = article.get('cluster_id')
        if cluster_id is not None:
            clusters[cluster_id].append(article)


    # --- 4. ⭐️ [수정] 각 클러스터의 대표 기사 '정보' 추출 ---
    representative_articles_list = []

    print("🔄 각 클러스터의 대표 기사 상세 정보를 추출합니다...")

    sorted_cluster_ids = sorted(clusters.keys())

    for cluster_id in sorted_cluster_ids:
        article_list_for_this_cluster = clusters[cluster_id]
        
        if article_list_for_this_cluster:
            
            # ⭐️ 대표 기사 선정
            # (만약 랜덤으로 뽑고 싶다면: representative_article = random.choice(article_list_for_this_cluster))
            # representative_article = article_list_for_this_cluster[0]
            representative_article = random.choice(article_list_for_this_cluster)
            
            # ⭐️ [수정] 제목만 뽑는 대신, 원하는 정보로 새 딕셔너리 생성
            article_details = {
                "title": representative_article.get('title'),
                "url": representative_article.get('url'),
                "body": representative_article.get('body'),
            }
            
            representative_articles_list.append(article_details)
            

    return representative_articles_list



def cluster_save_data(articles:list[dict[str, any]], keyword:str):
    '''
    저장
    '''
    
    # 오늘 날짜
    today_str = date.today().strftime('%Y-%m-%d')
    output_filename = f'{keyword}_Article_{today_str}.json'
    

    # (폴더가 없다면 생성)
    output_dir = f'data/news/{today_str}'
    os.makedirs(output_dir, exist_ok=True)
    output_filepath = os.path.join(output_dir, output_filename)

    print(f'{output_filepath}로 json 형식으로 기사들을 저장합니다.')


    try:
        with open(output_filepath, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=4)

    except IOError as e:
        print(f"파일 저장 중 오류 발생: {e}")



