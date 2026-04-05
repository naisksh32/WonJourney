# 실행 방향
# 1. 네이버 API로 키워드 뉴스 기사 URL들 저장
# 2. 저장한 URL로 BeautifulSoup을 활용해 파싱
import os
import json
import time
import requests
import urllib.parse
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from datetime import date
import difflib
import re

import os # 👈 1. [FIX] 'os'를 임포트
from dotenv import load_dotenv # 👈 2. [FIX] 'load_dotenv'를 임포트

def load_info() -> dict[str, str]:
    '''
    dot_env에서 정보를 가지고 와서 헤더를 설정
    '''
    try:
        # .env 파일에서 필요 정보 로드
        load_dotenv()

        # os.environ.get()을 사용해 환경 변수에서 값 불러오기
        client_id = os.environ.get("NAVER_CLIENT_ID")
        client_secret = os.environ.get("NAVER_CLIENT_SECRET")

        # ⭐️ 3. [FIX] 키가 존재하는지 *반드시* 확인
        if not client_id or not client_secret:
            print("❌ [오류] .env 파일에 NAVER_CLIENT_ID 또는 NAVER_CLIENT_SECRET이 없습니다.")
            return {} # 👈 (422 오류 방지) 실패 시 빈 딕셔너리 반환

        # API 요청 헤더 설정
        headers = {
            "X-Naver-Client-Id": client_id,
            "X-Naver-Client-Secret": client_secret,
        }
        return headers
    
    # ⭐️ 4. [FIX] 'except:' 대신 구체적인 오류를 잡도록 수정
    except Exception as e:
        print(f"❌ [오류] load_info 함수 실행 중 예외 발생: {e}")
        return {} # 👈 (422 오류 방지) 실패 시 빈 딕셔너리 반환

# ----------------------------------------------------------------------------------------------------
# 네이버 API를 활용하여 URL 수집

def collect_link_with_naver_API(keyword:str, headers:dict[str, str], news_count:int=3) -> list[str]:
    '''
    사용자가 설정한 관심 분야에 따라 뉴스 기사 LINK를 수집
    
    Input: 
        - keywords: 사용자의 관심 분야 (List[str])
        - headers: Naver API 인증 헤더 (Dict[str, str])
        - news_count: 키워드당 수집할 'naver' 링크 목표 개수

    Use: 네이버 API
    
    Output:
        - 관심분야 별 뉴스 링크 리스트(Link[str])
    '''
    
    display_count = 100     # 한번에 보여지는 기사 수

    print(f'{keyword}를 키워드로 네이버 뉴스 기사를 수집합니다!')

    encoded_keyword = urllib.parse.quote(keyword)    

    links_for_keyword = []              # 수집한 기사 URL을 저장할 리스트
    
    # 💡 [수정] 중복 제거를 위해 목표 개수보다 넉넉하게(3배수) 링크를 수집합니다.
    # (링크 단계에서는 내용을 모르니 일단 많이 가져옵니다)
    target_link_pool_size = news_count * 3

    # 키워드를 바탕으로 뉴스 링크 수집
    for start_index in range(1, 1001, 100):
        
        api_url = f"https://openapi.naver.com/v1/search/news.json?query={encoded_keyword}&display={display_count}&start={start_index}&sort=sim"

        print(f"--- [API 요청] {start_index}번째부터 {display_count}개 수집 ---")

        try:
            response = requests.get(api_url, headers=headers)
            
            if response.status_code == 200:
                news_data = response.json()
                items = news_data.get('items', [])
                
                if not items:
                    print("더 이상 수집할 기사가 없습니다.")
                    break
                
                for item in items:
                    if 'naver' in item['link']:
                        links_for_keyword.append(item['link'])

                        # 넉넉하게 모았으면 중단
                        if len(links_for_keyword) >= target_link_pool_size:
                            break
                
                if len(links_for_keyword) >= target_link_pool_size:
                    break
                    
            else:
                print(f"Error Code: {response.status_code}")
                print(f"Error Message: {response.text}")
                break

        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")
            break

        time.sleep(0.5)
        

    print(f"\n--- [링크 수집 완료] {len(links_for_keyword)}개의 후보 링크 확보 ---")
    return links_for_keyword
# ----------------------------------------------------------------------------------------------------
def clean_text(text: str) -> str:
    """
    비교를 위해 특수문자, 공백, 대괄호[...] 내용을 제거하여 순수 텍스트만 남깁니다.
    예: "[단독] 삼성전자, 주가 상승" -> "삼성전자주가상승"
    """
    # 1. 대괄호와 그 안의 내용 제거 ([포토], [종합] 등)
    text = re.sub(r'\[.*?\]', '', text)
    text = re.sub(r'\(.*?\)', '', text)
    # 2. 특수문자 제거 및 공백 제거
    text = re.sub(r'[^\w]', '', text) 
    return text

def is_similar(text1: str, text2: str, threshold: float = 0.6) -> bool:
    """
    정제된 텍스트 기준으로 유사도를 비교합니다.
    """
    clean1 = clean_text(text1)
    clean2 = clean_text(text2)
    
    if not clean1 or not clean2:
        return False
        
    return difflib.SequenceMatcher(None, clean1, clean2).ratio() > threshold

# ----------------------------------------------------------------------------------------------------
# 모은 URL로 본문 크롤링

def news_crawling(links:list[str], target_count:int=100)->list[dict[str, any]]:
    '''
    모은 뉴스 기사 링크를 바탕으로 뉴스 기사 본문 크롤링
    
    Input:
        - links: 앞서 수집한 뉴스 기사 링크들
        - target_count: 수집할 기사 수
        
    Output:
        - 크롤링 및 필터링이 완료된 기사 딕셔너리의 리스트
        [
            {'idx': 0, 'title': '...', 'body': '...'},
            {'idx': 1, 'title': '...', 'body': '...'}
        ]
    '''

    # 스크래핑용 헤더 (브라우저 위장)
    scraper_headers = {
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36")
    }

    # 모든 기사 데이터를 저장할 리스트
    all_articles_data = []
    collected_signatures = [] # 👈 중복 검사용 제목 리스트

    # 링크 리스트들을 다시 반복 진행
    for url in links:
        
        if len(all_articles_data) >= target_count:
            print(f"🎉   목표 {target_count}개 달성. 키워드 크롤링을 종료합니다.")
            break

        # 뉴스 기사 본문 크롤링
        try:
            response = requests.get(url, headers=scraper_headers, timeout=10)   # requests로 HTML 소스 가져오기
            response.raise_for_status()                                         # 오류 발생 시 예외 처리

            # BeautifulSoup으로 HTML 파싱
            soup = BeautifulSoup(response.text, "html.parser")

            # 사이트에 맞는 CSS 선택자로 본문 영역 찾기
            ### 네이버 본문 선택자: #dic_area  - 네이버 기사로 양식을 통일해서 쉽게 크롤링
            content_area = soup.select_one("#dic_area")
            title_area = soup.select_one("#title_area span")
            date_area = soup.select_one(".media_end_head_info_datestamp_time")


            # 본문 내역에서 추가 전처리
            if content_area and title_area and date_area:

                # 사진 부가 설명 제거
                unwanted_descriptions = content_area.select("em.img_desc")
                for tag in unwanted_descriptions:
                    tag.decompose()
                
                # 본문 텍스트 추출
                # .get_text()로 태그를 모두 제거하고 순수 텍스트만 가져옴
                article_date = date_area.get_text(strip=True)
                article_text = content_area.get_text(strip=True)
                article_title = title_area.get_text(strip=True)

                if len(article_text) < 50: # 너무 짧은 본문 패스
                    continue

                # 만약 본문 영역이 비어있고, 사진의 설명이 있으면, 본문 내용을 사진의 내용으로 바꿈
                if article_text == '' and unwanted_descriptions:
                    all_descs = [tag.get_text(strip=True) for tag in unwanted_descriptions]
                    article_text = " ".join(all_descs)

                # ⭐️ [FIX] 중복 기사 필터링 로직
                is_duplicate = False
                article_signature = {
                    'title': article_title,
                    'body_start': article_text[:100] # 본문 앞 100자
                }
                
                for saved in collected_signatures:
                    # 1. 제목이 비슷하거나
                    title_sim = is_similar(article_title, saved['title'], threshold=0.35)
                    # 2. 본문 시작 부분이 비슷하면 중복
                    body_sim = is_similar(article_text[:100], saved['body_start'], threshold=0.5)
                    
                    if title_sim or body_sim:
                        print(f"  🚫 [중복 제거] {article_title[:15]}... (유사도: T={title_sim}/B={body_sim})")
                        is_duplicate = True
                        break
                
                if is_duplicate:
                    continue

                # json 형태로 해당 정보들을 저장
                article_data = {
                    "idx"   : len(all_articles_data),
                    "date"  : article_date,
                    "title" : article_title,
                    "url"   : url,
                    "body"  : article_text
                }

                all_articles_data.append(article_data)
                collected_signatures.append(article_signature)
                print(f"  ✅ [수집 {len(all_articles_data)}/{target_count}] {article_title[:20]}...")
                
            else:
                print(f"  ❌ [패스] (파싱 실패) {url}")

            
            time.sleep(1) # (필수) 서버 예의

        except requests.exceptions.RequestException as e:
            print(f"HTTP 요청 오류: {e}")
        except Exception as e:
            print(f"오류 발생: {e}")

    return all_articles_data

# ----------------------------------------------------------------------------------------------------

def save_json(article_data, keyword):
    # 오늘 날짜
    today_str = date.today().strftime('%Y-%m-%d')
    output_filename = f'{keyword}_Article_{today_str}.json'
    
    # (폴더가 없다면 생성)
    output_dir = f'data/news/{keyword}'
    os.makedirs(output_dir, exist_ok=True)
    output_filepath = os.path.join(output_dir, output_filename)

    print(f'{output_filepath}로 json 형식으로 기사들을 저장합니다.')


    try:
        with open(output_filepath, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, ensure_ascii=False, indent=4)
            
        print(f"🎉 [저장 완료] 총 {len(article_data)}건의 기사가 {output_filepath} 파일에 저장되었습니다.")

    except IOError as e:
        print(f"파일 저장 중 오류 발생: {e}")

# ----------------------------------------------------------------------------------------------------
