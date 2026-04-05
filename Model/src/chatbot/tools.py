# 필요 툴이 있을시 해당 문서에 추가 
import os
import json

from langchain_core.tools import tool
from tavily import TavilyClient
import yfinance as yf

from dotenv import load_dotenv
from pathlib import Path

# 환경 변수 로드 (Resource deadlock 방지)
env_path = Path(__file__).resolve().parent.parent.parent.parent / ".env"
if env_path.exists():
    try:
        load_dotenv(dotenv_path=env_path, override=False)
    except OSError:
        # Resource deadlock 등 파일 읽기 오류 시 무시 (환경 변수는 이미 설정되어 있을 수 있음)
        pass
else:
    # .env 파일이 없으면 기본 load_dotenv() 호출 (현재 디렉토리에서 찾기)
    try:
        load_dotenv(override=False)
    except OSError:
        pass




# API 키 가져오기
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")

# 클라이언트 초기화 (키가 없으면 None으로 둠 - 실행 시 에러 처리)
if TAVILY_API_KEY:
    tavily = TavilyClient(api_key=TAVILY_API_KEY)
else:
    print("🚨 경고: TAVILY_API_KEY가 없습니다. 검색 도구가 작동하지 않습니다.")
    tavily = None


# ---------------------------------------------------------
# 1. 검색을 통해 정보를 찾고자 할 때
@tool
def tavily_search_tool(query: str) -> str:
    """
    tavily_search_tool은 검색을 활용하여 답변의 근거를 더욱 높이는 도구입니다.
    주로 사용자부터 입력된 내용에 대해 답변을 생성할 때, 근거를 더욱 높이기 위해 사용합니다.
    이 외에도 다른 도구를 사용 시 추가적인 정보를 찾기 위해 사용합니다.
    """

    if not tavily:
        return "Error: Tavily API Key is missing on server."
    
    try:
        response = tavily.search(
            query=query,
            search_depth="basic",
            topic='general',
            max_results=5
        )
        
        raw_results = response.get("results", [])
        if not raw_results:
            return "검색 결과가 없습니다. 다른 키워드로 검색해 보세요."
        results = [
            {
                "title": r["title"],
                "url": r["url"],
                "content": r["content"],
                "published_date": r.get("published_date", "Unknown")
            }
            for r in raw_results
        ]

        return json.dumps(results, ensure_ascii=False)
    
    except Exception as e:
        return f"Search failed: {str(e)}"
# ---------------------------------------------------------
# 2. yf를 사용하여 현재 주가를 파악
@tool
def get_stock_price(ticker: str) -> str:
    """
    [CRITICAL TOOL] Fetches REAL-TIME stock prices.
    
    WHEN TO USE:
    - ALWAYS use this tool when the user asks for "price", "stock value", "market trend", or "current status" of a company.
    - NEVER guess the price. If you don't use this tool, your answer will be wrong.
    
    HOW TO USE:
    1. Find the Ticker Symbol first (use 'tavily_search_tool' if unknown).
    2. Format the ticker:
       - Korean KOSPI: append '.KS' (e.g., '005930.KS')
       - Korean KOSDAQ: append '.KQ' (e.g., '247540.KQ')
       - US Stocks: symbol only (e.g., 'AAPL')
    3. Input ONLY the formatted ticker string.
    """
    print(f"🔎 검색 시작: {ticker}")
    try:
        # [수정] 강제 .KS 붙이는 로직 삭제 -> AI가 정확한 티커를 넣어주도록 유도
        # 만약 AI가 실수로 숫자만 보냈을 때를 대비한 방어 로직 정도는 OK
        if ticker.isdigit():
            return "Error: Please provide the full ticker with suffix (e.g., 005930.KS or 247540.KQ). Search for the ticker first."

        stock = yf.Ticker(ticker)
        hist = stock.history(period="1d")
        
        if hist.empty:
            return f"No data found for ticker: {ticker}. Please check if the ticker symbol or suffix (.KS/.KQ) is correct."
        
        price = hist['Close'].iloc[-1]
        # 통화 정보 가져오기 (API 호출이 느릴 수 있어 예외처리)
        try:
            currency = stock.info.get('currency', 'KRW')
        except:
            currency = "KRW" if ".KS" in ticker or ".KQ" in ticker else "USD"
        
        return f"Ticker: {ticker}, Current Price: {price:,.0f} {currency}"
        
    except Exception as e:
        return f"Error fetching stock data: {e}"
# ---------------------------------------------------------

# anwser = get_stock_price('005930.KS')
# print(anwser)

# print("\n--- [테스트 2: 에코프로비엠 (코스닥 정상)] ---")
# print(get_stock_price("247540.KQ"))

# print("\n--- [테스트 3: 미국 주식 (애플 정상)] ---")
# print(get_stock_price("AAPL"))

# print("\n--- [테스트 4: 숫자만 입력 (실패 유도)] ---")
# print(get_stock_price("005930"))  # 에러 메시지가 잘 나오는지 확인

# print("\n--- [테스트 5: 없는 종목 (실패 유도)] ---")
# print(get_stock_price("999999.KS")) # 데이터 없음 메시지 확인