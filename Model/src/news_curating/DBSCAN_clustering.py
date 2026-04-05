
# import numpy as np
# from sklearn.cluster import DBSCAN
# import logging
# from collections import defaultdict


# logger = logging.getLogger(__name__)
# # ---------------------------------------------------------------------------------------------------

# def clustering(articles: list[dict[str, any]], dbscan_eps:float=0.5, dbscan_min_samples:int=3):
#     '''
#     기사들의 summary_vector를 기반으로 클러스터링을 수행합니다.
#     '''

#     # 벡터 추출
#     vectors = []
#     valid_article_indices = []

#     for i, article in enumerate(articles):
#         if article.get('summary_vector'):
#             vectors.append(article['summary_vector'])
#             valid_article_indices.append(i) # 원본 리스트의 인덱스 저장

#     if not vectors:
#         logger.error("❌ 오류: 유효한 'summary_vector'를 가진 기사가 없습니다.")
#         print("❌ 오류: 유효한 'summary_vector'를 가진 기사가 없습니다.")
#         return []


#     # --- 3. DBSCAN 실행 ---
#     print(f"🔄 DBSCAN 클러스터링 실행 (eps={dbscan_eps}, min_samples={dbscan_min_samples})...")
#     logger.info(f"🔄 DBSCAN 클러스터링 실행 (eps={dbscan_eps}, min_samples={dbscan_min_samples})...")

#     try:

#         X = np.array(vectors)

#         db = DBSCAN(
#             eps=dbscan_eps,
#             min_samples=dbscan_min_samples,
#             metric="cosine" # 👈 (필수) 코사인 거리 사용
#         ).fit(X)

#         # 결과 라벨 (예: [-1, 0, 0, 1, -1, 0, ...])
#         cluster_labels = db.labels_

#     except Exception as e:
#         logger.error(f"❌ DBSCAN 클러스터링 실패: {e}")
#         print(f"❌ DBSCAN 클러스터링 실패: {e}")
#         return []


#     # --- 4. 결과 분석 및 "메인 클러스터" 선정 ---
#     clusters = defaultdict(list)
#     for i, label in enumerate(cluster_labels):
#         original_article_index = valid_article_indices[i]
#         article = articles[original_article_index]
    
#         article['cluster_id'] = int(label)
#         clusters[int(label)].append(article)

#     # ⭐️ (NEW) 노이즈가 아닌(-1이 아닌) 클러스터들을 '크기(size)'와 함께 저장
#     real_clusters_info = []

#     print("\n--- [클러스터링 결과 분석] ---")
#     logger.info("--- [클러스터링 결과 분석] ---")
#     for cluster_id, cluster_articles in clusters.items():
#         size = len(cluster_articles)
#         if cluster_id == -1:
#             print(f"  ➡️ Cluster -1 (노이즈/이상치): {size}개 기사 발견 (-> 제거됨)")
#             logger.info(f"  ➡️ Cluster -1 (노이즈): {size}개 기사 제외됨")
#         else:
#             print(f"  ➡️ Cluster {cluster_id}: {size}개 기사 발견")
#             logger.info(f"  ➡️ Cluster {cluster_id}: {size}개 기사 발견")
#             # ⭐️ 노이즈가 아닌 클러스터의 (ID, 크기, 기사리스트)를 저장
#             real_clusters_info.append( (cluster_id, size, cluster_articles) )

#     # ⭐️ (NEW) 클러스터 크기(size)를 기준으로 내림차순 정렬
#     # (lambda item: item[1]은 'size'를 의미)
#     real_clusters_info.sort(key=lambda item: item[1], reverse=True)

#     # ⭐️ (NEW) 정렬된 리스트에서 상위 5개 클러스터만 선택
#     top_5_clusters = real_clusters_info[:5]

#     if not top_5_clusters:
#         print("❌ [오류] 메인 클러스터를 찾지 못했습니다. (모두 노이즈로 처리됨)")
#         print("   'eps' 값을 조금 높여보세요 (예: 0.55 또는 0.6)")
#         return []

#     print(f"\n✅ [메인 주제 선정] 상위 {len(top_5_clusters)}개 클러스터를 저장합니다.")
#     for (cid, csize, caricles) in top_5_clusters:
#         print(f"  -> Cluster {cid} (총 {csize}개)")



#     # --- 5. [수정] 상위 5개 클러스터의 기사만 파일에 저장 ---
#     all_clustered_articles = []

#     for cluster_id, size, cluster_articles in top_5_clusters:
#         # ⭐️ 상위 5개 그룹의 기사 리스트만 'extend'로 합침
#         all_clustered_articles.extend(cluster_articles)

#     # (idx 0부터 새로 부여)
#     for new_index, article in enumerate(all_clustered_articles):
#         article['idx'] = new_index

#     return all_clustered_articles

# # ---------------------------------------------------------------------------------------------------
