from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional, Tuple
from app.modules.news.model import News, NewsSentiment
from app.modules.users.model import StockTheme, UserInterest
from app.utils.performance import measure_time
from app.utils.logging_utils import log_request, log_success, log_error, log_warning
import logging

logger = logging.getLogger(__name__)


class Repository:
    def __init__(self, db: Session):
        self.db = db

    def get_news_by_user_interests(self, user_id: int, limit: Optional[int] = None) -> List[News]:
        """
        사용자의 관심 산업에 맞는 뉴스 기사를 조회합니다. (최신순, 날짜 제한 없음)
        
        간단한 프로세스:
        1. user_interests.theme_keyword (themes.id) → stock_themes.keyword_id로 직접 매칭
        2. stock_themes.asset_name 조회
        3. news.keyword = stock_themes.asset_name (최신순 정렬)
        """
        log_request("NewsRepository", "get_news_by_user_interests", user_id=user_id, limit=limit)
        
        try:
            with measure_time("관심 산업별 뉴스 DB 쿼리", threshold_seconds=3.0):
                # 1. 사용자의 관심 산업 ID 목록 조회
                user_interests = (
                    self.db.query(UserInterest.theme_keyword)
                    .filter(UserInterest.user_id == user_id)
                    .all()
                )
                
                if not user_interests:
                    log_warning("NewsRepository", "사용자의 관심 산업이 없음", user_id=user_id)
                    return []
                
                theme_ids = [interest.theme_keyword for interest in user_interests]
                
                # 2. themes 테이블에서 keyword 조회
                from app.modules.users.model import Theme
                themes = (
                    self.db.query(Theme.keyword)
                    .filter(Theme.id.in_(theme_ids))
                    .all()
                )
                theme_keywords = [t.keyword for t in themes if t.keyword]
                
                logger.info(f"[NewsRepository] 🔍 디버깅 - theme_ids: {theme_ids}, theme_keywords: {theme_keywords}")
                
                # 3. stock_themes 테이블에서 keyword가 theme_keywords와 일치하는 asset_name 조회
                stock_themes = (
                    self.db.query(StockTheme.asset_name, StockTheme.keyword)
                    .filter(StockTheme.keyword.in_(theme_keywords))
                    .distinct()
                    .all()
                )
                
                asset_names = [st.asset_name for st in stock_themes if st.asset_name]
                
                logger.info(f"[NewsRepository] 🔍 디버깅 - stock_themes 조회 결과: {len(stock_themes)}개")
                logger.info(f"[NewsRepository] 🔍 디버깅 - 매칭된 asset_names (최대 10개): {asset_names[:10]}")
                
                if not asset_names:
                    # 더 자세한 디버깅 정보 출력
                    all_stock_themes = self.db.query(StockTheme.keyword, StockTheme.asset_name).limit(20).all()
                    logger.warning(f"[NewsRepository] 매칭되는 기업명이 없음")
                    logger.warning(f"[NewsRepository] 🔍 디버깅 - stock_themes 테이블 샘플 (최대 20개): {[(st.keyword, st.asset_name) for st in all_stock_themes]}")
                    logger.warning(f"[NewsRepository] 🔍 디버깅 - theme_keywords와 매칭 시도: {theme_keywords}")
                    return []
                
                # 4. news 테이블에서 keyword가 asset_names와 일치하는 뉴스 조회 (최신순, 날짜 제한 없음)
                logger.info(f"[NewsRepository] 🔍 디버깅 - news.keyword로 조회 시도, asset_names: {asset_names[:10]}...")
                
                # news 테이블의 keyword 샘플 확인
                news_keywords_sample = self.db.query(News.keyword).distinct().limit(20).all()
                news_keywords_list = [nk[0] for nk in news_keywords_sample if nk[0]]
                logger.info(f"[NewsRepository] 🔍 디버깅 - news 테이블의 keyword 샘플 (최대 20개): {news_keywords_list}")
                
                query = (
                    self.db.query(News)
                    .filter(News.keyword.in_(asset_names))
                    .order_by(News.created_at.desc())
                )
                
                # limit이 있으면 적용, 없으면 모든 뉴스 조회
                if limit and limit > 0:
                    query = query.limit(limit)
                
                news_list = query.all()
                
                logger.info(f"[NewsRepository] 🔍 디버깅 - news 조회 결과: {len(news_list)}개")
                if len(news_list) > 0:
                    logger.info(f"[NewsRepository] 🔍 디버깅 - 조회된 뉴스의 keyword 샘플: {[news.keyword for news in news_list[:5]]}")
            
            log_success("NewsRepository", "관심 산업별 뉴스 조회", result_count=len(news_list))
            return news_list
            
        except Exception as e:
            log_error("NewsRepository", "관심 산업별 뉴스 조회", e)
            raise

    def get_news_by_keyword(
        self, 
        keyword: str, 
        limit: Optional[int] = None,
        days: Optional[int] = None
    ) -> List[News]:
        """
        키워드(기업명)로 뉴스를 검색합니다.
        DB에 저장된 뉴스만 반환합니다 (반드시 DB에서 가져옴).
        
        Args:
            keyword: 검색할 키워드/기업명
            limit: 반환할 최대 뉴스 개수
            days: 최근 N일 이내 뉴스만 조회
        
        Returns:
            뉴스 목록 (DB에서 가져온 것만)
        """
        log_request("NewsRepository", "get_news_by_keyword", keyword=keyword, limit=limit, days=days)
        
        try:
            with measure_time("키워드 뉴스 DB 쿼리", threshold_seconds=2.0):
                from datetime import datetime, timedelta
                
                # 정확히 일치하는 키워드 검색
                query = self.db.query(News).filter(News.keyword == keyword)
                
                # 날짜 필터링
                if days:
                    cutoff_date = datetime.now() - timedelta(days=days)
                    query = query.filter(News.created_at >= cutoff_date)
                
                # 최신순 정렬
                query = query.order_by(News.created_at.desc())
                
                # 개수 제한
                if limit:
                    query = query.limit(limit)
                
                news_list = query.all()
            
            if len(news_list) == 0:
                log_warning("NewsRepository", f"키워드 '{keyword}'로 검색한 결과가 없음")
            
            log_success("NewsRepository", "키워드 뉴스 조회", result_count=len(news_list))
            return news_list
            
        except Exception as e:
            log_error("NewsRepository", "키워드 뉴스 조회", e)
            raise

    def get_latest_news(
        self,
        limit: Optional[int] = None,
        keyword: Optional[str] = None
    ) -> List[News]:
        """
        최신 뉴스를 조회합니다.
        DB에 저장된 뉴스만 반환합니다 (반드시 DB에서 가져옴).
        
        Args:
            limit: 반환할 최대 뉴스 개수
            keyword: 필터링할 키워드/기업명 (선택)
        
        Returns:
            뉴스 목록 (DB에서 가져온 것만)
        """
        logger.info(f"[NewsRepository] 🔍 DB 최신 뉴스 조회 시작 - limit: {limit}, keyword: {keyword}")
        
        try:
            query = self.db.query(News)
            
            # 키워드 필터링
            if keyword:
                query = query.filter(News.keyword == keyword)
                logger.info(f"[NewsRepository] 키워드 필터링: {keyword}")
            
            # 최신순 정렬
            query = query.order_by(News.created_at.desc())
            
            # 개수 제한
            if limit:
                query = query.limit(limit)
            
            news_list = query.all()
            logger.info(f"[NewsRepository] ✅ DB에서 최신 뉴스 조회 완료: {len(news_list)}개")
            
            # DB에 뉴스가 있는지 확인 (디버깅용)
            if len(news_list) == 0:
                total_news_count = self.db.query(News).count()
                logger.warning(f"[NewsRepository] ⚠️ 최신 뉴스 조회 결과가 없습니다. (전체 뉴스 개수: {total_news_count})")
            
            return news_list
            
        except Exception as e:
            logger.error(f"[NewsRepository] ❌ DB 최신 뉴스 조회 실패: {type(e).__name__}: {str(e)}")
            logger.exception(f"[NewsRepository] 전체 스택 트레이스:")
            raise

    def get_older_news(
        self,
        before_date: Optional[str] = None,
        limit: Optional[int] = 50,
        offset: Optional[int] = 0
    ) -> List[News]:
        """
        이전 뉴스들을 조회합니다 (페이지네이션 지원).
        
        Args:
            before_date: 이 날짜 이전의 뉴스만 조회 (YYYY-MM-DD 형식, 선택)
            limit: 반환할 최대 뉴스 개수 (기본값: 50)
            offset: 건너뛸 뉴스 개수 (페이지네이션용, 기본값: 0)
        
        Returns:
            뉴스 목록
        """
        log_request("NewsRepository", "get_older_news", before_date=before_date, limit=limit, offset=offset)
        
        try:
            with measure_time("이전 뉴스 DB 쿼리", threshold_seconds=2.0):
                from datetime import datetime
                
                query = self.db.query(News)
                
                # 날짜 필터링
                if before_date:
                    try:
                        cutoff_date = datetime.strptime(before_date, "%Y-%m-%d")
                        query = query.filter(News.created_at < cutoff_date)
                    except ValueError:
                        log_warning("NewsRepository", "잘못된 날짜 형식, 날짜 필터링 스킵", before_date=before_date)
                
                # 최신순 정렬
                query = query.order_by(News.created_at.desc())
                
                # 페이지네이션
                if offset:
                    query = query.offset(offset)
                if limit:
                    query = query.limit(limit)
                
                news_list = query.all()
            
            log_success("NewsRepository", "이전 뉴스 조회", result_count=len(news_list))
            return news_list
            
        except Exception as e:
            log_error("NewsRepository", "이전 뉴스 조회", e)
            raise

    def get_news_by_company_name_from_sentiment(
        self,
        company_name: str,
        limit: Optional[int] = None,
        days: Optional[int] = None
    ) -> Tuple[List[News], dict]:
        """
        news_sentiment 테이블에서 company_name으로 조회한 후,
        해당하는 news_id들로 news 테이블에서 뉴스를 조회합니다.
        
        Args:
            company_name: 검색할 기업명
            limit: 반환할 최대 뉴스 개수
            days: 최근 N일 이내 뉴스만 조회
        
        Returns:
            (뉴스 목록, 감성 분석 결과 딕셔너리)
            감성 분석 결과 딕셔너리: {news_id: {company_name: sentiment_str, ...}, ...}
        """
        log_request("NewsRepository", "get_news_by_company_name_from_sentiment", company_name=company_name, limit=limit, days=days)
        
        try:
            with measure_time("news_sentiment 기반 뉴스 조회", threshold_seconds=2.0):
                from datetime import datetime, timedelta
                from sqlalchemy import text
                
                # 1. news_sentiment 테이블에서 company_name으로 news_id 조회 (raw SQL 사용 - id 컬럼이 없을 수 있음)
                base_query = """
                    SELECT news_id, company_name, sentiment, created_at
                    FROM news_sentiment
                    WHERE company_name = :company_name
                """
                params = {"company_name": company_name}
                
                # 날짜 필터링 (news_sentiment의 created_at 기준)
                if days:
                    cutoff_date = datetime.now() - timedelta(days=days)
                    base_query += " AND created_at >= :cutoff_date"
                    params["cutoff_date"] = cutoff_date
                
                query = text(base_query)
                result = self.db.execute(query, params)
                sentiment_records = result.fetchall()
            
            logger.info(f"[NewsRepository] ✅ news_sentiment에서 '{company_name}' 조회 완료: {len(sentiment_records)}개 레코드")
            
            if not sentiment_records:
                logger.warning(f"[NewsRepository] ⚠️ '{company_name}'에 대한 감성 분석 결과가 없습니다.")
                return [], {}
            
            # news_id 목록 추출 및 감성 분석 결과 매핑
            news_ids = [record[0] for record in sentiment_records]  # record[0] = news_id
            sentiment_map = {}
            for record in sentiment_records:
                news_id = record[0]  # news_id
                comp_name = record[1]  # company_name
                sentiment_value = record[2]  # sentiment
                
                if news_id not in sentiment_map:
                    sentiment_map[news_id] = {}
                # sentiment 값을 그대로 저장 (나중에 service에서 변환)
                sentiment_map[news_id][comp_name] = sentiment_value
            
            logger.info(f"[NewsRepository] 추출된 news_id 개수: {len(news_ids)}개")
            
            # 2. news 테이블에서 news_id들로 뉴스 조회
            query = self.db.query(News).filter(News.id.in_(news_ids))
            
            # 날짜 필터링 (news의 created_at 기준)
            if days:
                cutoff_date = datetime.now() - timedelta(days=days)
                query = query.filter(News.created_at >= cutoff_date)
            
            # 최신순 정렬
            query = query.order_by(News.created_at.desc())
            
            # 개수 제한
            if limit:
                query = query.limit(limit)
            
            news_list = query.all()
            logger.info(f"[NewsRepository] ✅ news 테이블에서 뉴스 조회 완료: {len(news_list)}개")
            
            return news_list, sentiment_map
            
        except Exception as e:
            logger.error(f"[NewsRepository] ❌ news_sentiment 기반 뉴스 조회 실패: {type(e).__name__}: {str(e)}")
            logger.exception(f"[NewsRepository] 전체 스택 트레이스:")
            raise