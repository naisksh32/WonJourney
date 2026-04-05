# 포트폴리오 질문 유형 감지
# 챗봇에서 포트폴리오 관련 질문을 분류하는 함수들

from .terms import PORTFOLIO_TERMS


def is_portfolio_chat_query(query: str) -> bool:
    """
    포트폴리오 관련 질문인지 판단합니다.
    (용어 설명, 개인 분석, 일반 조언 모두 포함)
    """
    portfolio_keywords = [
        # 포트폴리오 관련
        '포트폴리오', '포폴', '보유종목', '보유 종목',
        # 투자 관련
        '리밸런싱', '분산투자', '자산배분', '자산 배분',
        # 지표 관련
        'mdd', '최대낙폭', '샤프비율', '샤프', '알파', '베타',
        '수익률', '변동성', 'cagr',
        # 상품 관련
        'etf', '리츠', '인덱스', '채권',
        # 분석 관련
        '백테스팅', '벤치마크',
        # 일반 투자
        '투자', '종목', '주식', '펀드',
    ]
    
    query_lower = query.lower()
    
    # 1. 기본 키워드 체크
    for keyword in portfolio_keywords:
        if keyword in query_lower:
            return True
    
    # 2. 용어 사전의 모든 키워드도 체크 (기회비용, 복리, 단리 등)
    for term in PORTFOLIO_TERMS.keys():
        if term in query_lower:
            return True
    
    return False


def is_portfolio_term_query(query: str) -> bool:
    """
    포트폴리오 용어 설명 질문인지 판단합니다.
    예: "MDD가 뭐야?", "샤프비율이 뭔가요?"
    """
    term_patterns = [
        '뭐야', '뭔가', '무엇', '무슨', '의미', '뜻이',
        '설명해', '알려줘', '가르쳐', '어떤 거',
        '뭐지', '뭘까', '뭔지',
    ]
    
    query_lower = query.lower()
    
    # 용어가 포함되어 있고, 설명을 요청하는 패턴이 있는지
    has_term = False
    for term in PORTFOLIO_TERMS.keys():
        if term in query_lower:
            has_term = True
            break
    
    if not has_term:
        return False
    
    for pattern in term_patterns:
        if pattern in query:
            return True
    
    return False


def is_personal_portfolio_query(query: str) -> bool:
    """
    개인 포트폴리오 분석 질문인지 판단합니다.
    (사용자 데이터 조회가 필요한 질문)
    
    예: "내 포트폴리오 분석해줘", "내 수익률 어때?"
    """
    personal_keywords = [
        # 1인칭 + 포트폴리오
        '내 포트폴리오', '내 포폴', '나의 포트폴리오',
        '제 포트폴리오', '제 포폴',
        # 1인칭 + 자산
        '내 수익률', '내 자산', '내 종목', '내 투자',
        '제 수익률', '제 자산',
        # 분석 요청 (포트폴리오 맥락에서)
        '내 mdd', '내 리스크',
    ]
    
    query_lower = query.lower()
    
    for keyword in personal_keywords:
        if keyword in query_lower:
            return True
    
    # "분석해줘" + 포트폴리오 키워드 조합
    if ('분석' in query or '평가' in query or '진단' in query):
        if ('포트폴리오' in query_lower or '포폴' in query_lower):
            return True
    
    return False


def is_portfolio_advice_query(query: str) -> bool:
    """
    일반적인 포트폴리오 조언 질문인지 판단합니다.
    (개인 데이터 없이 일반 지식으로 답변 가능)
    
    예: "포트폴리오 어떻게 구성해?", "분산투자 어떻게 해?"
    """
    advice_patterns = [
        '어떻게', '방법', '추천', '조언',
        '좋을까', '나을까', '해야', '하면',
    ]
    
    # 개인 질문이 아니고, 조언 패턴이 있으면
    if is_personal_portfolio_query(query):
        return False
    
    if not is_portfolio_chat_query(query):
        return False
    
    for pattern in advice_patterns:
        if pattern in query:
            return True
    
    return False

