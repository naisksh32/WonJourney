# import os
# import json
# import torch
# import logging
# from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
# from sentence_transformers import SentenceTransformer
# import time


# logger = logging.getLogger(__name__)

# # --- 전역 변수 선언 ---
# KOBART_TOKENIZER = None
# KOBART_MODEL = None
# SENTENCE_MODEL = None
# DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# # --- 모델 로드 함수 ---
# def load_KoBART_model():
#     '''
#     서버 시작 시 KoBART 요약 모델을 로드합니다.
#     '''
#     global KOBART_TOKENIZER, KOBART_MODEL, DEVICE

#     logger.info(f"🔄 KoBART 요약 모델(Device: {DEVICE}) 로드 중...")

#     try:
#         kobart_model_name = 'digit82/kobart-summarization'
#         KOBART_TOKENIZER = AutoTokenizer.from_pretrained(kobart_model_name)
#         KOBART_MODEL = AutoModelForSeq2SeqLM.from_pretrained(kobart_model_name).to(DEVICE)
#         logger.info("✅ KoBART 모델 로드 완료.")

#     except Exception as e:
#         logger.error(f"🚨 모델 로딩 실패: {e}")

# def load_SBERT_model():
#     '''
#     서버 시작 시 SBERT 모델을 로드합니다.
#     '''
#     global SENTENCE_MODEL, DEVICE

#     logger.info(f"🔄 SBERT 모델 로드 중...")

#     try:
#         sentence_model_name = 'distiluse-base-multilingual-cased-v1'
#         SENTENCE_MODEL = SentenceTransformer(sentence_model_name).to(DEVICE)
#         logger.info("✅ SBERT 모델 로드 완료.")

#     except Exception as e:
#         logger.error(f"🚨 SBERT 모델 로딩 실패: {e}")

# # ---------------------------------------------------------------
# # 기사 전문(body)를 요약
# # input: articles
# def summarize_body(articles: list[dict[str, any]]):
#     """
#     전역 로드된 KoBART 모델을 사용하여 기사 본문을 요약합니다.
#     """

#     global KOBART_MODEL, KOBART_TOKENIZER, DEVICE

#     if KOBART_MODEL is None or KOBART_TOKENIZER is None:
#         logger.error("🚨 KoBART 모델이 로드되지 않았습니다. 요약을 수행할 수 없습니다.")
#         return articles


#     start_time = time.perf_counter()
#     logger.info(f"🔄 {len(articles)}개의 기사를 요약 중...")
    

#     for article in articles:
        
#         article_idx = article.get('idx', 'N/A')
#         article_body = article.get('body')
        
#         if not article_body:
#             print(f"⚠️ [스킵] idx: {article_idx} - 본문(body)이 없습니다.")
#             article['summary'] = None
#             continue
    
#         print(f"🔄 [요약 중] idx: {article_idx} (제목: {article.get('title', '')[:20]}...)")

#         try:
#             # 1. 텍스트를 토큰화 (KoBART 최대 길이 1024로 자동 절삭)
#             inputs = KOBART_TOKENIZER.encode(
#                 article_body, 
#                 return_tensors='pt',    # 👈 PyTorch 텐서로 반환
#                 max_length=1024,        # 👈 KoBART 최대 입력 길이
#                 truncation=True         # 👈 1024 토큰이 넘으면 자동으로 자름
#             ).to(DEVICE)

#             # 2. 요약 생성
#             summary_ids = KOBART_MODEL.generate(
#                 inputs, 
#                 max_length=150,  # 👈 요약문의 최대 길이 (조절 가능)
#                 min_length=30,   # 👈 요약문의 최소 길이 (조절 가능)
#                 num_beams=4,     # (빔 서치 사용)
#                 length_penalty=2.0,
#                 early_stopping=True
#             )

#             # 3. 토큰을 다시 텍스트로 변환 (디코딩)
#             summary_text = KOBART_TOKENIZER.decode(
#                 summary_ids.squeeze().tolist(), 
#                 skip_special_tokens=True
#             )

#             # 4. 딕셔너리에 'summary' 키로 저장
#             article['summary'] = summary_text.strip()
#             print(f"  -> ✅ [성공]")

#         except Exception as e:
#             print(f"  -> ❌ [오류] idx: {article_idx} 요약 실패: {e}")
#             article['summary'] = None # 실패 시 None 저장

#     end_time = time.time()
#     print(f"\n--- [요약 완료] ---")
#     print(f"총 소요 시간: {end_time - start_time:.2f}초")
#     logger.info(f"✅ 요약 완료 (소요시간: {time.perf_counter() - start_time:.2f}초)")

#     return articles
# # output: articles(요약 추가)
# # ---------------------------------------------------------------
# # 요약을 벡터화
# # input: articles
# def summarize_vector(articles: list[dict[str, any]]):
#     """
#     전역 로드된 SBERT 모델을 사용하여 요약문을 벡터화합니다.
#     """
#     global SENTENCE_MODEL

#     # 1. (안전 확인) 전역 모델이 로드되었는지 확인
#     if not SENTENCE_MODEL:
#         logger.error("❌ SBERT 모델이 로드되지 않았습니다.")
#         return articles


#     # 1. 텍스트 리스트 준비 (Fallback 로직 포함)
#     texts_to_vectorize = []
#     indices_to_update = [] # 텍스트가 있는 기사의 원래 인덱스

#     for i, article in enumerate(articles):
#         summary_text = article.get('summary')
#         if not summary_text:
#             summary_text = article.get('title')
        
#         if summary_text:
#             texts_to_vectorize.append(summary_text)
#             indices_to_update.append(i) # 'i'번째 기사
#         else:
#             article['summary_vector'] = None # 둘 다 없으면 None
#             print(f"⚠️ [스킵] idx: {article.get('idx', 'N/A')} - 요약/제목 모두 없음")

#     # 2. (⭐️ 배치 처리) 텍스트 리스트를 *한 번에* 벡터화
#     if texts_to_vectorize:
#         try:
#             print(f"🔄 {len(texts_to_vectorize)}개의 텍스트를 배치 벡터화합니다...")
#             logger.info(f"🔄 {len(texts_to_vectorize)}개 텍스트 벡터화 중...")
#             all_vectors = SENTENCE_MODEL.encode(
#                 texts_to_vectorize, 
#                 show_progress_bar=False
#             )
            
#             # 3. 'articles' 리스트에 다시 매핑
#             for i, vector in zip(indices_to_update, all_vectors):
#                 articles[i]['summary_vector'] = vector.tolist()
            
#             print("  -> ✅ [배치 벡터화 성공]")
#             logger.info("✅ 벡터화 완료")

#         except Exception as e:
#             print(f"❌ [오류] 배치 벡터화 중 오류 발생: {e}")

#     return articles
# # output: articles
# # ---------------------------------------------------------------
# # json 파일로 기사를 저장
# # input: articels, output_filepath
# def save_articles_to_json(articles_list: list[dict[str, any]], output_filepath: str):
#     '''
#     기사 딕셔너리 리스트를 JSON 파일로 저장합니다.
    
#     Input:
#         - articles_list (List[Dict]): 저장할 기사 리스트
#         - output_filepath (str): 저장할 파일 경로 (예: 'data/articles_sorted.json')
#     '''
    
#     print(f"\n🔄 {output_filepath} 파일로 저장합니다...")
#     try:
#         with open(output_filepath, 'w', encoding='utf-8') as f:
#             json.dump(articles_list, f, ensure_ascii=False, indent=4)
        
#         print(f"🎉 [저장 완료] 총 {len(articles_list)}건의 기사가 {output_filepath}에 저장되었습니다.")

#     except IOError as e:
#         print(f"❌ [파일 저장 오류] {e}")
#     except Exception as e:
#         print(f"❌ [알 수 없는 저장 오류] {e}")
# # ---------------------------------------------------------------
