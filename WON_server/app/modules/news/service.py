from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from app.modules.news.repository import Repository
from app.modules.news.schema import NewsResponse, NewsListResponse
from app.modules.news.model import NewsSentiment
from app.modules.users.model import StockTheme, UserInterest, Theme
from app.utils.performance import measure_time, PerformanceTimer
from app.utils.logging_utils import log_request, log_success, log_error, log_warning
import logging
import enum

logger = logging.getLogger(__name__)

# 사용자 관심 산업 캐시 (메모리 기반)
# {user_id: [theme_keyword_str1, theme_keyword_str2, ...]}
_user_interests_cache: Dict[int, List[str]] = {}

def _get_cached_user_interests(user_id: int) -> Optional[List[str]]:
    """캐시에서 사용자 관심 산업 키워드 조회"""
    if user_id in _user_interests_cache:
        logger.info(f"[NewsService] ✅ 캐시에서 사용자 관심 산업 조회: user_id={user_id}, keywords={_user_interests_cache[user_id]}")
        return _user_interests_cache[user_id]
    return None

def _set_cached_user_interests(user_id: int, keywords: List[str]):
    """사용자 관심 산업 키워드를 캐시에 저장"""
    _user_interests_cache[user_id] = keywords
    logger.info(f"[NewsService] 💾 캐시에 사용자 관심 산업 저장: user_id={user_id}, keywords={keywords}")

def _update_cached_user_interests(user_id: int, user_interests_response: List[Any], db: Session):
    """사용자 관심 산업 캐시 업데이트 (저장/수정 시 호출) - themes 테이블 사용"""
    with measure_time("사용자 관심 산업 캐시 업데이트", threshold_seconds=0.5):
        # UserInterestResponse 객체에서 theme_keyword(theme_id)를 추출
        theme_ids = []
        for item in user_interests_response:
            if hasattr(item, 'theme_keyword') and item.theme_keyword:
                theme_ids.append(item.theme_keyword)
            elif isinstance(item, dict) and 'theme_keyword' in item:
                theme_ids.append(item['theme_keyword'])
        
        # themes 테이블에서 keyword 조회
        from app.modules.users.model import Theme
        keywords = []
        if theme_ids:
            themes = (
                db.query(Theme.keyword)
                .filter(Theme.id.in_(theme_ids))
                .all()
            )
            keywords = [t.keyword for t in themes if t.keyword]
        
        _user_interests_cache[user_id] = keywords
        logger.debug(f"[NewsService] 🔄 캐시 업데이트: user_id={user_id}, keywords={keywords}")

def _invalidate_user_interests_cache(user_id: int):
    """사용자 관심 산업 캐시 무효화 (관심 산업 삭제 시 호출)"""
    if user_id in _user_interests_cache:
        del _user_interests_cache[user_id]
        logger.info(f"[NewsService] 🗑️ 캐시 무효화: user_id={user_id}")

def initialize_user_interests_cache(db: Session):
    """서버 시작 시 모든 사용자의 관심 산업을 캐시에 로드"""
    logger.info("[NewsService] 모든 사용자 관심 산업 캐시 초기화 시작...")
    try:
        all_user_interests = db.query(UserInterest).all()
        
        # user_id별로 그룹화
        grouped_interests: Dict[int, List[int]] = {}
        for ui in all_user_interests:
            if ui.user_id not in grouped_interests:
                grouped_interests[ui.user_id] = []
            grouped_interests[ui.user_id].append(ui.theme_keyword)
        
        # theme_id를 keyword 문자열로 변환하기 위한 맵 생성
        theme_ids = list(set(tid for ids in grouped_interests.values() for tid in ids))
        themes = db.query(Theme).filter(Theme.id.in_(theme_ids)).all()
        theme_id_to_keyword_map = {theme.id: theme.keyword for theme in themes}

        for user_id, theme_keyword_ids in grouped_interests.items():
            keywords = [theme_id_to_keyword_map.get(tid, f"Unknown_{tid}") for tid in theme_keyword_ids]
            _user_interests_cache[user_id] = keywords
        
        logger.info(f"[NewsService] ✅ 사용자 관심 산업 캐시 초기화 완료: {len(_user_interests_cache)}명")
    except Exception as e:
        logger.error(f"[NewsService] ❌ 사용자 관심 산업 캐시 초기화 중 오류 발생: {e}")
        logger.exception(f"[NewsService] 전체 스택 트레이스:")


class Service:
    def __init__(self, db: Session):
        self.db = db
        self.repo = Repository(db)

    def _get_sentiment_map(self, news_ids: List[int]) -> Dict[int, Dict[str, str]]:
        """
        뉴스 ID 목록에 대한 감정분석 결과를 조회하여 매핑합니다.
        DB에 id 컬럼이 없을 수 있으므로 직접 쿼리를 작성합니다.
        """
        sentiment_map: Dict[int, Dict[str, str]] = {}
        
        if not news_ids:
            logger.debug(f"[NewsService] 뉴스 ID가 없어 감성 분석 결과 조회 스킵")
            return sentiment_map
        
        log_request("NewsService", "_get_sentiment_map", news_count=len(news_ids))
        
        try:
            with measure_time("감성 분석 DB 쿼리", threshold_seconds=2.0):
                # DB에 id 컬럼이 없을 수 있으므로 필요한 컬럼만 직접 조회
                # SQLAlchemy ORM 대신 raw SQL 사용 (SQL injection 방지를 위해 파라미터 바인딩 사용)
                # news_ids가 많을 수 있으므로 배치로 처리
                sentiment_records = []
                batch_size = 100
                for i in range(0, len(news_ids), batch_size):
                    batch_ids = news_ids[i:i + batch_size]
                    placeholders = ','.join([f':id_{j}' for j in range(len(batch_ids))])
                    params = {f'id_{j}': batch_ids[j] for j in range(len(batch_ids))}
                    query = text(f"""
                        SELECT news_id, company_name, sentiment
                        FROM news_sentiment
                        WHERE news_id IN ({placeholders})
                    """)
                    result = self.db.execute(query, params)
                    sentiment_records.extend(result.fetchall())
        except Exception as query_error:
            log_error("NewsService", "감성 분석 쿼리 실행", query_error)
            sentiment_records = []
        
        if len(sentiment_records) == 0:
            log_warning("NewsService", "news_sentiment 테이블에서 데이터를 찾을 수 없음", news_ids_count=len(news_ids))
        
        # 감성 분석 결과 매핑
        for record in sentiment_records:
            news_id = record[0]
            company_name = record[1]
            sentiment_value = record[2]
            
            if news_id not in sentiment_map:
                sentiment_map[news_id] = {}
            
            try:
                sentiment_str = self._convert_sentiment_enum_to_str(sentiment_value)
                sentiment_map[news_id][company_name] = sentiment_str
            except Exception as e:
                log_warning("NewsService", "감성 분석 변환 실패", news_id=news_id, company=company_name, error=str(e))
                sentiment_map[news_id][company_name] = "중립"
        
        log_success("NewsService", "감성 분석 결과 조회", result_count=len(sentiment_map), records_count=len(sentiment_records))
        return sentiment_map

    def _convert_sentiment_enum_to_str(self, db_value) -> str:
        """DB의 sentiment 값을 "긍정"/"부정"/"중립"으로 변환"""
        if db_value is None:
            logger.warning(f"[NewsService] sentiment 값이 None입니다.")
            return "중립"
        
        db_str = str(db_value.value).strip() if isinstance(db_value, enum.Enum) else str(db_value).strip()
        
        if db_str == "0":
            return "부정"
        elif db_str == "1":
            return "중립"
        elif db_str == "2":
            return "긍정"
        elif db_str in ["긍정", "부정", "중립"]:
            return db_str
        else:
            logger.warning(f"[NewsService] 알 수 없는 sentiment 값: '{db_str}' (원본: {db_value}), 기본값 '중립'으로 설정")
            return "중립"

    def get_curated_news_by_interests(self, user_id: int, limit: Optional[int] = None) -> NewsListResponse:
        """
        사용자의 관심 산업에 맞는 뉴스 기사를 조회합니다. (최신순, 날짜 제한 없음, themes 테이블 사용 안 함)
        """
        log_request("NewsService", "get_curated_news_by_interests", user_id=user_id, limit=limit)
        timer = PerformanceTimer("관심 산업별 뉴스 조회")
        
        try:
            # 1. 뉴스 조회 (Repository에서 최신순 정렬, 날짜 제한 없음)
            timer.start("뉴스 조회")
            news_list = self.repo.get_news_by_user_interests(user_id, limit)
            timer.end("뉴스 조회")
            
            if not news_list:
                log_warning("NewsService", "뉴스가 없음")
                return NewsListResponse(news=[], total=0, user_interests=[])
            
            # 2. 뉴스별 theme_keyword 매핑 (stock_themes.keyword 사용, themes 테이블 사용 안 함)
            timer.start("테마 매핑 조회")
            news_keywords = [news.keyword for news in news_list if news.keyword]
            stock_theme_map: Dict[str, List[str]] = {}
            
            if news_keywords:
                # 뉴스의 기업명(asset_name)에 해당하는 모든 테마 조회
                stock_themes_for_mapping = (
                    self.db.query(StockTheme.asset_name, StockTheme.keyword)
                    .filter(StockTheme.asset_name.in_(news_keywords))
                    .all()
                )
                
                for st in stock_themes_for_mapping:
                    if st.asset_name and st.keyword:
                        if st.asset_name not in stock_theme_map:
                            stock_theme_map[st.asset_name] = []
                        if st.keyword not in stock_theme_map[st.asset_name]:
                            stock_theme_map[st.asset_name].append(st.keyword)
            timer.end("테마 매핑 조회")
            
            # 3. 사용자 관심 테마 키워드 조회 (themes 테이블 사용)
            timer.start("사용자 관심 테마 조회")
            user_interests = (
                self.db.query(UserInterest.theme_keyword)
                .filter(UserInterest.user_id == user_id)
                .all()
            )
            theme_ids = [interest.theme_keyword for interest in user_interests]
            
            # themes 테이블에서 keyword 조회
            from app.modules.users.model import Theme
            themes = (
                self.db.query(Theme.keyword)
                .filter(Theme.id.in_(theme_ids))
                .all()
            )
            interest_keywords = [t.keyword for t in themes if t.keyword]
            timer.end("사용자 관심 테마 조회")
            
            # 4. 감성 분석 결과 조회
            timer.start("감성 분석 조회")
            news_ids = [news.id for news in news_list]
            sentiment_map = self._get_sentiment_map(news_ids)
            timer.end("감성 분석 조회")
            
            # 5. NewsResponse로 변환
            timer.start("뉴스 응답 변환")
            news_responses = []
            skipped_count = 0
            matched_count = 0
            
            for news in news_list:
                if news.keyword and news.keyword in stock_theme_map:
                    theme_keywords = stock_theme_map[news.keyword]  # 기업의 모든 테마
                    
                    # 사용자 관심 테마와 교집합 찾기
                    matched_themes = [t for t in theme_keywords if t in interest_keywords]
                    
                    if matched_themes:
                        matched_count += 1
                        sentiment_result = sentiment_map.get(news.id, {})
                        
                        # 각 매칭된 테마별로 뉴스를 추가 (여러 섹션에 표시)
                        for theme_keyword in matched_themes:
                            news_responses.append(
                                NewsResponse(
                                    id=news.id,
                                    keyword=news.keyword,
                                    theme_keyword=theme_keyword,
                                    news=news.news,
                                    created_at=news.created_at,
                                    title=news.title,
                                    body=news.body,
                                    url=news.url,
                                    summary=news.summary,
                                    background=news.background,
                                    thinking_about=news.thinking_about,
                                    question=news.question,
                                    answer=news.answer.value if news.answer else None,
                                    commentary=news.commentary,
                                    sentiment=sentiment_result,
                                )
                            )
                    else:
                        skipped_count += 1
                else:
                    skipped_count += 1
                    logger.warning(f"[NewsService] ⚠️ theme_keyword를 찾을 수 없는 뉴스 건너뛰기: id={news.id}, keyword={news.keyword}, stock_theme_map keys: {list(stock_theme_map.keys())[:5]}")
            timer.end("뉴스 응답 변환")
            
            timer.log_summary(threshold_seconds=5.0)
            log_success("NewsService", "관심 산업별 뉴스 조회", result_count=len(news_responses), matched=matched_count, skipped=skipped_count)
            
            result = NewsListResponse(
                news=news_responses,
                total=len(news_responses),
                user_interests=interest_keywords,
            )
            
            return result
            
        except Exception as e:
            timer.log_summary()
            log_error("NewsService", "관심 산업별 뉴스 조회", e)
            raise

    def get_news_by_keyword(
        self,
        keyword: str,
        limit: Optional[int] = None,
        days: Optional[int] = None
    ) -> NewsListResponse:
        """
        키워드(기업명)로 뉴스를 검색합니다.
        """
        log_request("NewsService", "get_news_by_keyword", keyword=keyword, limit=limit, days=days)
        
        try:
            with measure_time("키워드 뉴스 조회", threshold_seconds=2.0):
                news_list = self.repo.get_news_by_keyword(keyword, limit, days)
                
                # 감성 분석 데이터 조회
                news_ids = [news.id for news in news_list]
                sentiment_map = self._get_sentiment_map(news_ids)
                
                # News 모델을 NewsResponse로 변환
                news_responses = [
                    NewsResponse(
                        id=news.id,
                        keyword=news.keyword,
                        theme_keyword=None,  # 키워드 검색에서는 theme_keyword 불필요
                        news=news.news,
                        created_at=news.created_at,
                        title=news.title,
                        body=news.body,
                        url=news.url,
                        summary=news.summary,
                        background=news.background,
                        thinking_about=news.thinking_about,
                        question=news.question,
                        answer=news.answer.value if news.answer else None,
                        commentary=news.commentary,
                        sentiment=sentiment_map.get(news.id, {}),  # 감성 분석 결과 추가
                    )
                    for news in news_list
                ]
            
            result = NewsListResponse(
                news=news_responses,
                total=len(news_responses),
                user_interests=[]  # 키워드 검색에서는 user_interests 불필요
            )
            
            log_success("NewsService", "키워드 뉴스 조회", result_count=len(news_responses))
            return result
            
        except Exception as e:
            log_error("NewsService", "키워드 뉴스 조회", e)
            raise

    def get_news_by_company_name_from_sentiment(
        self,
        company_name: str,
        limit: Optional[int] = None,
        days: Optional[int] = None
    ) -> NewsListResponse:
        """
        news_sentiment 테이블에서 company_name으로 조회한 후,
        해당하는 news_id들로 news 테이블에서 뉴스를 조회합니다.
        """
        logger.info(f"[NewsService] get_news_by_company_name_from_sentiment 시작 - company_name: {company_name}, limit: {limit}, days: {days}")
        
        try:
            # Repository에서 news_sentiment 기반으로 뉴스 조회
            news_list, sentiment_map_raw = self.repo.get_news_by_company_name_from_sentiment(
                company_name, limit, days
            )
            logger.info(f"[NewsService] ✅ 뉴스 조회 완료: {len(news_list)}개")
            
            # sentiment_map_raw의 값을 문자열로 변환
            sentiment_map: Dict[int, Dict[str, str]] = {}
            for news_id, company_sentiments in sentiment_map_raw.items():
                sentiment_map[news_id] = {}
                for comp_name, sentiment_value in company_sentiments.items():
                    sentiment_map[news_id][comp_name] = self._convert_sentiment_enum_to_str(sentiment_value)
            
            # News 모델을 NewsResponse로 변환
            news_responses = [
                NewsResponse(
                    id=news.id,
                    keyword=news.keyword,
                    theme_keyword=None,
                    news=news.news,
                    created_at=news.created_at,
                    title=news.title,
                    body=news.body,
                    url=news.url,
                    summary=news.summary,
                    background=news.background,
                    thinking_about=news.thinking_about,
                    question=news.question,
                    answer=news.answer.value if news.answer else None,
                    commentary=news.commentary,
                    sentiment=sentiment_map.get(news.id, {}),  # 감성 분석 결과 추가
                )
                for news in news_list
            ]
            
            result = NewsListResponse(
                news=news_responses,
                total=len(news_responses),
                user_interests=[]  # 키워드 검색에서는 user_interests 불필요
            )
            
            logger.info(f"[NewsService] ✅ news_sentiment 기반 뉴스 조회 완료: {len(news_responses)}개")
            return result
            
        except Exception as e:
            logger.error(f"[NewsService] ❌ 오류 발생: {type(e).__name__}: {str(e)}")
            logger.exception(f"[NewsService] 전체 스택 트레이스:")
            raise

    def search_news_by_keyword_with_fallback(
        self,
        keyword: str,
        limit: Optional[int] = None,
        days: Optional[int] = None
    ) -> NewsListResponse:
        """
        키워드로 뉴스를 검색합니다. 
        먼저 news_sentiment 테이블에서 company_name으로 검색하고,
        결과가 없거나 부족하면 news.keyword로 fallback 검색합니다.
        """
        log_request("NewsService", "search_news_by_keyword_with_fallback", keyword=keyword, limit=limit, days=days)
        
        try:
            # 1. news_sentiment 테이블에서 먼저 검색
            result_from_sentiment = self.get_news_by_company_name_from_sentiment(
                company_name=keyword,
                limit=limit,
                days=days
            )
            
            # 결과가 충분하면 반환
            if result_from_sentiment.total > 0:
                log_success("NewsService", "news_sentiment 검색", result_count=result_from_sentiment.total)
                return result_from_sentiment
            
            # 2. 결과가 없으면 news.keyword로 fallback 검색
            log_warning("NewsService", "news_sentiment 검색 결과 없음, news.keyword로 fallback")
            result_from_keyword = self.get_news_by_keyword(
                keyword=keyword,
                limit=limit,
                days=days
            )
            
            log_success("NewsService", "news.keyword fallback 검색", result_count=result_from_keyword.total)
            return result_from_keyword
            
        except Exception as e:
            log_error("NewsService", "키워드 fallback 검색", e)
            raise

    def get_latest_news(
        self,
        limit: Optional[int] = None,
        keyword: Optional[str] = None
    ) -> NewsListResponse:
        """
        최신 뉴스를 조회합니다.
        """
        logger.info(f"[NewsService] get_latest_news 시작 - limit: {limit}, keyword: {keyword}")
        
        try:
            news_list = self.repo.get_latest_news(limit, keyword)
            logger.info(f"[NewsService] ✅ 뉴스 조회 완료: {len(news_list)}개")
            
            # 감정분석 데이터 조회
            news_ids = [news.id for news in news_list]
            sentiment_map = self._get_sentiment_map(news_ids)
            
            # News 모델을 NewsResponse로 변환
            news_responses = [
                NewsResponse(
                    id=news.id,
                    keyword=news.keyword,
                    theme_keyword=None,
                    news=news.news,
                    created_at=news.created_at,
                    title=news.title,
                    body=news.body,
                    url=news.url,
                    summary=news.summary,
                    background=news.background,
                    thinking_about=news.thinking_about,
                    question=news.question,
                    answer=news.answer.value if news.answer else None,
                    commentary=news.commentary,
                    sentiment=sentiment_map.get(news.id, {}),  # 감정분석 결과 추가
                )
                for news in news_list
            ]
            
            result = NewsListResponse(
                news=news_responses,
                total=len(news_responses),
                user_interests=[]
            )
            
            return result
            
        except Exception as e:
            logger.error(f"[NewsService] ❌ 오류 발생: {type(e).__name__}: {str(e)}")
            logger.exception(f"[NewsService] 전체 스택 트레이스:")
            raise

    def get_older_news(
        self,
        before_date: Optional[str] = None,
        limit: Optional[int] = 50,
        offset: Optional[int] = 0
    ) -> NewsListResponse:
        """
        이전 뉴스들을 조회합니다 (페이지네이션 지원).
        """
        log_request("NewsService", "get_older_news", before_date=before_date, limit=limit, offset=offset)
        
        try:
            with measure_time("이전 뉴스 조회", threshold_seconds=2.0):
                news_list = self.repo.get_older_news(before_date, limit, offset)
                
                # 감정분석 데이터 조회
                news_ids = [news.id for news in news_list]
                sentiment_map = self._get_sentiment_map(news_ids)
                
                # News 모델을 NewsResponse로 변환
                news_responses = [
                    NewsResponse(
                        id=news.id,
                        keyword=news.keyword,
                        theme_keyword=None,
                        news=news.news,
                        created_at=news.created_at,
                        title=news.title,
                        body=news.body,
                        url=news.url,
                        summary=news.summary,
                        background=news.background,
                        thinking_about=news.thinking_about,
                        question=news.question,
                        answer=news.answer.value if news.answer else None,
                        commentary=news.commentary,
                        sentiment=sentiment_map.get(news.id, {}),  # 감정분석 결과 추가
                    )
                    for news in news_list
                ]
            
            result = NewsListResponse(
                news=news_responses,
                total=len(news_responses),
                user_interests=[]
            )
            
            log_success("NewsService", "이전 뉴스 조회", result_count=len(news_responses))
            return result
            
        except Exception as e:
            log_error("NewsService", "이전 뉴스 조회", e)
            raise
