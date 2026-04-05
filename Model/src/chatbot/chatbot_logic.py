import os
import re
import logging
from typing import Annotated, TypedDict, List, Sequence
from operator import itemgetter
from dotenv import load_dotenv
from pathlib import Path
import httpx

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

# AWS Bedrock
import boto3

# LangChain & LangGraph
from langchain_aws import ChatBedrock
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langsmith import traceable

# 로깅 설정 (가장 먼저 설정)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 프롬프트, tools 정의 임포트
from src.chatbot import rule

# 커스텀 도구 임포트 시도
try:
    from src.chatbot.tools import tavily_search_tool, get_stock_price
    custom_tools_available = True
except ImportError:
    custom_tools_available = False

# MCP 도구 임포트 시도 (모듈 임포트 시점에는 체크하지 않음)
mcp_tools_available = False
mcp_financial_tool = None
mcp_company_list_tool = None
mcp_tools_module_loaded = False
check_mcp_server_func = None

try:
    from src.chatbot.mcp_tools import (
        search_financial_data_tool, 
        get_company_list_tool, 
        search_news_by_keyword_tool,
        get_latest_news_tool,
        check_mcp_server
    )
    mcp_tools_module_loaded = True
    check_mcp_server_func = check_mcp_server
    logger.info("✅ MCP 도구 모듈 로드 완료 (서버 연결은 나중에 확인)")
except ImportError as e:
    logger.warning(f"⚠️ MCP 도구 모듈 로드 실패: {e}")
except Exception as e:
    logger.warning(f"⚠️ MCP 도구 모듈 로드 중 오류: {e}")


def _clean_markdown(text: str, preserve_links: bool = False) -> str:
    """
    챗봇 응답에서 마크다운 서식을 제거합니다.
    
    Args:
        text: 처리할 텍스트
        preserve_links: True이면 링크와 헤더를 유지 (뉴스 답변용)
    """
    if not text:
        return text
    
    # <reasoning> 태그 제거 (LLM의 추론 과정이 노출되는 것을 방지)
    text = re.sub(r'<reasoning>.*?</reasoning>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'&lt;reasoning&gt;.*?&lt;/reasoning&gt;', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # 뉴스 답변인지 확인 (링크가 있는 경우)
    has_links = bool(re.search(r'\[.*?\]\(https?://.*?\)', text))
    is_news_format = preserve_links or has_links or "##" in text or "###" in text
    
    if is_news_format:
        # 뉴스 답변: 링크와 헤더는 유지하고 다른 불필요한 마크다운만 제거
        # 링크 패턴을 임시로 보호
        link_pattern = r'\[([^\]]+)\]\(([^\)]+)\)'
        links = re.findall(link_pattern, text)
        text_without_links = re.sub(link_pattern, '___LINK_PLACEHOLDER___', text)
        
        # 볼드체 **텍스트** 제거 (헤더 제목 제외)
        text_without_links = re.sub(r'\*\*([^*]+)\*\*', r'\1', text_without_links)
        # 이탤릭체 *텍스트* 제거
        text_without_links = re.sub(r'(?<!\[)\*([^*]+)\*(?!\])', r'\1', text_without_links)
        # 코드 블록 제거
        text_without_links = re.sub(r'```[a-z]*\n?', '', text_without_links)
        # 인라인 코드 `텍스트` 제거
        text_without_links = re.sub(r'(?<!\[)`([^`]+)`(?!\])', r'\1', text_without_links)
        
        # 링크 복원 (원래 형식 유지)
        for title, url in links:
            # 제목에서 불필요한 마크다운 제거
            clean_title = title
            clean_title = re.sub(r'\*\*([^*]+)\*\*', r'\1', clean_title)
            clean_title = re.sub(r'\*([^*]+)\*', r'\1', clean_title)
            clean_title = re.sub(r'`([^`]+)`', r'\1', clean_title)
            text_without_links = text_without_links.replace('___LINK_PLACEHOLDER___', f'[{clean_title}]({url})', 1)
        
        return text_without_links.strip()
    else:
        # 일반 답변: 모든 마크다운 제거
        # 볼드체 **텍스트** → 텍스트
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        # 이탤릭체 *텍스트* → 텍스트
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        # 헤더 # 제거
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
        # 코드 블록 ```...``` 내용만 유지
        text = re.sub(r'```[a-z]*\n?', '', text)
        # 인라인 코드 `텍스트` → 텍스트
        text = re.sub(r'`([^`]+)`', r'\1', text)
        
        return text.strip()


def _format_news_response(text: str) -> str:
    """
    뉴스 답변의 가독성을 위해 줄바꿈을 개선합니다.
    특히 "투자 제안" 섹션의 형식을 개선합니다.
    """
    if not text:
        return text    
    # 일반적인 "- 제목: 내용" 형식도 개선 (콜론 뒤에 내용이 바로 오는 경우)
    # 단, 이미 줄바꿈이 있거나 다음 항목(-)이 오는 경우는 제외
    text = re.sub(r'(- [^:：\n]+[:：])\s+([^\n-]+(?!\n-))', r'\1\n  \2', text)
    
    # 섹션 헤더(##) 다음에 빈 줄이 없으면 추가
    text = re.sub(r'(## [^\n]+)\n([^\n#\s])', r'\1\n\n\2', text)
    
    # 서브헤더(###) 다음에 빈 줄이 없으면 추가
    text = re.sub(r'(### [^\n]+)\n([^\n\s-])', r'\1\n\n\2', text)
    
    # 리스트 항목(-) 다음에 내용이 바로 오면 줄바꿈 추가
    # 단, 이미 빈 줄이 있거나 다음 항목(-)이 오는 경우는 제외
    text = re.sub(r'(- [^\n]+)\n([^\n\s-])', r'\1\n\n\2', text)
    
    return text


def _remove_repetitions(text: str) -> str:
    """
    응답에서 반복되는 문장이나 내용을 제거합니다.
    """
    if not text:
        return text
    
    # 문장 단위로 분리
    sentences = re.split(r'[.!?。]\s+', text)
    seen = set()
    unique_sentences = []
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        
        # 핵심 키워드 추출 (3-5단어)
        words = sentence.split()
        if len(words) < 3:
            key = sentence.lower()
        else:
            # 핵심 키워드만 추출 (명사 위주)
            key = ' '.join(words[:5]).lower()
        
        # 유사한 문장이 이미 있으면 스킵
        is_duplicate = False
        for seen_key in seen:
            # 70% 이상 유사하면 중복으로 간주
            common_words = set(key.split()) & set(seen_key.split())
            similarity = len(common_words) / max(len(key.split()), len(seen_key.split()), 1)
            if similarity > 0.7:
                is_duplicate = True
                break
        
        if not is_duplicate:
            seen.add(key)
            unique_sentences.append(sentence)
    
    result = '. '.join(unique_sentences)
    if result and not result.endswith(('.', '!', '?', '。')):
        result += '.'
    
    return result.strip()


def _is_rag_no_data_response(text: str) -> bool:
    """
    RAG 응답이 "데이터 없음"을 의미하는지 확인합니다.
    이런 경우 웹 검색으로 폴백해야 합니다.
    """
    if not text:
        return True
    
    no_data_keywords = [
        "데이터 없음",
        "해당 기간 데이터가 없습니다",
        "정보가 없습니다",
        "데이터가 없습니다",
        "찾을 수 없습니다",
        "없습니다",
        "no data",
        "not found"
    ]
    
    text_lower = text.lower()
    for keyword in no_data_keywords:
        if keyword in text_lower:
            return True
    
    return False


# RAG 관련 임포트 (fs_rag 모듈에서 관리)
fs_rag_available = False
rag_integration = None

try:
    from src.fs_rag import chat_integration as rag_integration
    from src.fs_rag import pipeline as fs_rag_pipeline
    fs_rag_available = True
except ImportError:
    fs_rag_pipeline = None
    rag_integration = None

# 포트폴리오 챗봇 임포트
portfolio_chat_available = False
portfolio_chat = None

try:
    from src import portfolio_chat
    portfolio_chat_available = True
    logger.info("✅ 포트폴리오 챗봇 모듈 로드 완료")
except ImportError as e:
    logger.warning(f"⚠️ 포트폴리오 챗봇 모듈 로드 실패: {e}")

# --- 전역 변수 ---
llm_data = None       # 데이터 조회용 (Llama 3.2 11B) - 빠르고 가벼움
llm_reasoning = None  # 추론/분석용 (GPT-OSS-20B) - 강력한 추론 능력
agent_app = None


# --- 상태(State) 정의 ---
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


# --- 모델 및 에이전트 로드 함수 ---
async def load_chatbot_model():
    """
    [Lifespan] 서버 시작 시 LangGraph Agent + MCP 8090 클라이언트 동시 초기화
    """
    global llm_data, llm_reasoning, agent_app, mcp_tools_available, mcp_financial_tool, mcp_company_list_tool

    try:
        logger.info("⏳ LangGraph Agent + MCP 8090 클라이언트 초기화 중...")

        client = boto3.client("bedrock-runtime", region_name="us-west-2")

        # === 1. LLM 로드 (기존 코드 동일) ===
        llm_data = ChatBedrock(
            client=client,
            model_id="us.meta.llama3-2-11b-instruct-v1:0",
            model_kwargs={"temperature": 0.1, "max_gen_len": 1024, "top_p": 0.9}
        )
        logger.info("✅ Llama 3.2 11B 로드 완료")

        try:
            llm_reasoning = ChatBedrock(
                client=client,
                model_id="openai.gpt-oss-20b-1:0",
                model_kwargs={"temperature": 0.3, "max_tokens": 2048, "top_p": 0.95}
            )
            logger.info("✅ GPT-OSS-20B 로드 완료")
        except Exception as e:
            logger.warning(f"⚠️ GPT-OSS-20B 실패 → Llama 폴백: {e}")
            llm_reasoning = llm_data

        # === 2. FastAPI-MCP 8090 클라이언트 도구 생성 (핵심 변경) ===
        logger.info("🔗 FastAPI-MCP 8090포트 연결 테스트 중...")
        
        # 필요한 임포트 (동적)
        from langchain_core.tools import tool
        import asyncio
        from mcp.client.streamable_http import streamablehttp_client
        from mcp import ClientSession
        from langchain_core.messages import ToolMessage

        @tool
        async def search_financial_mcp(
            company: str, 
            metric: str, 
            period: str = None, 
            top_k: int = 5
        ) -> str:
            """FastAPI-MCP 8090 재무 RAG 검색 (우선순위 1위)"""
            try:
                mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8090") + "/mcp"
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        mcp_server_url,
                        json={
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "tools/call",
                            "params": {
                                "name": "search_financial_data",
                                "arguments": {
                                    "company": company,
                                    "metric": metric, 
                                    "period": period,
                                    "top_k": top_k
                                }
                            }
                        }
                    )
                    response.raise_for_status()
                    result = response.json()
                    return result.get("result", {}).get("content", [{}])[0].get("text", "데이터 없음")
            except Exception as e:
                logger.error(f"❌ MCP 8090 연결 실패: {e}")
                return f"MCP 서버(8090) 연결 실패: {str(e)}"

        @tool
        async def list_mcp_tools() -> str:
            """MCP 서버 도구 목록 조회"""
            try:
                mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8090") + "/mcp"
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        mcp_server_url,
                        json={
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "tools/list",
                            "params": {}
                        }
                    )
                    response.raise_for_status()
                    result = response.json()
                    tools_list = result.get("result", {}).get("tools", [])
                    return f"사용 가능 MCP 도구: {', '.join([t.get('name') for t in tools_list])}"
            except Exception as e:
                return f"MCP 도구 목록 조회 실패: {str(e)}"

        # MCP 연결 테스트
        import time
        max_retries = 5
        mcp_connected = False
        
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"🔍 MCP 8090 연결 테스트 (시도 {attempt}/{max_retries})")
                test_result = await search_financial_mcp.ainvoke({"company": "삼성전자", "metric": "매출액"})
                if "연결 실패" not in test_result and "8090" not in test_result:
                    mcp_connected = True
                    logger.info("✅ FastAPI-MCP 8090 연결 성공!")
                    break
                else:
                    logger.warning(f"⚠️ MCP 테스트 실패: {test_result[:100]}")
            except Exception as e:
                logger.warning(f"⚠️ MCP 연결 오류 (시도 {attempt}): {e}")
            
            if attempt < max_retries:
                time.sleep(2)

        # MCP 도구 활성화
        mcp_financial_tool = search_financial_mcp
        mcp_company_list_tool = list_mcp_tools
        mcp_tools_available = mcp_connected
        logger.info(f"✅ MCP 8090 {'연결 성공' if mcp_connected else '연결 실패 (웹 검색 폴백)'}")

        # === 3. 도구 설정 (MCP 우선순위) ===
        tools = []
        if mcp_tools_available:
            tools.extend([search_financial_mcp, list_mcp_tools])
            logger.info("🛠️ MCP 8090 도구 추가: search_financial, list_mcp_tools")

        # 기존 도구 추가
        if custom_tools_available:
            from src.chatbot.tools import tavily_search_tool, get_stock_price
            tools.extend([tavily_search_tool, get_stock_price])
            logger.info("🛠️ 커스텀 도구 추가")

        if not tools:
            from langchain_community.tools.tavily_search import TavilySearchResults
            tools = [TavilySearchResults(max_results=3)]
            logger.info("🛠️ 기본 Tavily 도구")

        logger.info(f"✅ 총 {len(tools)}개 도구 로드: {[t.name for t in tools]}")

        # === 4. LangGraph Agent 빌드 (기존과 동일) ===
        llm_with_tools = llm_data.bind_tools(tools)

        def chatbot_node(state: AgentState):
            return {"messages": [llm_with_tools.invoke(state["messages"])]}

        from langgraph.graph import StateGraph, START, END
        from langgraph.graph.message import add_messages
        from langgraph.prebuilt import ToolNode, tools_condition
        
        workflow = StateGraph(AgentState)
        workflow.add_node("agent", chatbot_node)
        workflow.add_node("tools", ToolNode(tools))
        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges("agent", tools_condition)
        workflow.add_edge("tools", "agent")
        
        agent_app = workflow.compile()
        logger.info("🚀 LangGraph + MCP 8090 Agent 완전 초기화 완료!")

    except Exception as e:
        logger.error(f"🚨 초기화 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())



# --- 포트폴리오 챗봇 응답 생성 ---
def _generate_portfolio_response(query: str, history: list[dict], portfolio_data: dict = None) -> str:
    """
    포트폴리오 관련 질문에 대해 GPT-OSS-20B (추론 모델)로 답변을 생성합니다.
    
    - 용어 설명 → 사전에서 즉시 답변
    - 개인 분석 → 포트폴리오 데이터 + GPT-OSS-20B
    - 복잡한 질문 → 웹 검색 + GPT-OSS-20B
    """
    global llm_reasoning
    
    # portfolio_chat 모듈 사용
    if portfolio_chat_available and portfolio_chat:
        # Tavily 검색 함수 생성
        tavily_tool = TavilySearchResults(max_results=2)
        def tavily_search(search_query: str):
            try:
                return tavily_tool.invoke(search_query)
            except Exception as e:
                logger.warning(f"Tavily 검색 실패: {e}")
                return []
        
        # LLM invoke 함수 (GPT-OSS-20B - 추론 모델)
        def llm_invoke(prompt: str):
            if llm_reasoning is None:
                raise RuntimeError("GPT-OSS-20B 모델이 로드되지 않았습니다.")
            return llm_reasoning.invoke(prompt)
        
        # 포트폴리오 챗봇 응답 생성 (GPT-OSS-20B 사용)
        return portfolio_chat.generate_portfolio_chat_response(
            query=query,
            portfolio_data=portfolio_data,
            llm_invoke=llm_invoke,
            tavily_search=tavily_search,
        )
    
    # 폴백: 기존 방식 (GPT-OSS-20B)
    logger.warning("⚠️ portfolio_chat 모듈 없음 - GPT-OSS-20B 폴백")
    global llm_reasoning
    
    if llm_reasoning is None:
        return "죄송합니다. 모델이 로드되지 않았습니다."
    
    portfolio_prompt = f"""당신은 포트폴리오 투자 전문가입니다. 사용자의 질문에 한국어로 간결하게 답변하세요.

[질문]
{query}

[답변 규칙]
- 한국어로 답변
- 3-5문장으로 간결하게
- 초보자도 이해하기 쉽게

[답변]"""

    try:
        response = llm_reasoning.invoke(portfolio_prompt)
        answer = response.content if hasattr(response, 'content') else str(response)
        logger.info("✅ 포트폴리오 답변 생성 완료 (GPT-OSS-20B 폴백)")
        return _clean_markdown(answer)
    except Exception as e:
        logger.error(f"🚨 포트폴리오 답변 실패: {e}")
        return f"답변 생성 중 오류가 발생했습니다: {str(e)}"


# --- 챗봇 응답 생성 함수 ---
@traceable(
    run_type="chain", 
    name="Chatbot Logic",
    tags=["chatbot", "react-agent"],    # 👈 챗봇 전용 태그
    metadata={"module": "chatbot", "model_type": "bedrock-llama3"}
)
def generate_chat_response(history: list[dict]) -> str:
    global agent_app, llm_data, llm_reasoning

    # 에이전트 로드 확인
    if agent_app is None:
        load_chatbot_model()
        if agent_app is None:
            return "죄송합니다. 서버 내부 오류로 모델이 로드되지 않았습니다."

    try:
        # 가장 최근 사용자 메시지 추출
        user_query = ""
        for msg in reversed(history):
            if msg.get('role') == 'user':
                user_query = msg.get('content', '')
                break
        
        # === 질문 유형 판단 ===
        # 1. 포트폴리오 질문 감지 (portfolio_chat 모듈 우선)
        is_portfolio = False
        if portfolio_chat_available and portfolio_chat:
            is_portfolio = portfolio_chat.is_portfolio_chat_query(user_query)
        elif fs_rag_available and rag_integration:
            is_portfolio = rag_integration.is_portfolio_query(user_query)
        
        # 2. 뉴스 질문 감지
        is_news = False
        if fs_rag_available and rag_integration:
            is_news = rag_integration.is_news_query(user_query)
        
        # === 1. 포트폴리오 질문 → GPT-OSS-20B (추론 모델) ===
        if is_portfolio:
            logger.info("💼 포트폴리오 질문 감지 - GPT-OSS-20B 사용")
            try:
                # TODO: 사용자 포트폴리오 데이터 조회 (추후 구현)
                portfolio_data = None
                response = _generate_portfolio_response(user_query, history, portfolio_data)
                if response and "오류" not in response:
                    cleaned = _clean_markdown(response)
                    deduplicated = _remove_repetitions(cleaned)
                    return deduplicated
                logger.info("⚠️ 포트폴리오 답변 실패 - 웹 검색으로 폴백")
            except Exception as e:
                logger.warning(f"⚠️ 포트폴리오 처리 실패, 웹 검색으로 폴백: {e}")
        
        # === 재무 질문 감지 (RAG 기반 정확한 데이터 제공을 위해) ===
        is_financial = False
        is_reasoning = False
        if fs_rag_available and rag_integration:
            is_financial = rag_integration.is_financial_query(user_query)
            is_reasoning = rag_integration.is_reasoning_query(user_query)
        
        # === 재무 질문 처리: MCP RAG 수치 조회 → LLM 답변 생성 ===
        if is_financial:
            logger.info("💰 재무 질문 감지 - MCP RAG 수치 조회")
            
            try:
                # 1. 질문에서 회사명, 지표, 기간 파싱
                rag_context, detected_company = rag_integration.get_rag_context(user_query)
                
                # 기간 추출
                from src.fs_rag import retriever
                period_dict = retriever.extract_period_from_query(user_query)
                detected_period = None
                if period_dict:
                    year = period_dict.get("year")
                    quarter = period_dict.get("quarter")
                    if year and quarter:
                        detected_period = f"{year} {quarter}"
                    elif year:
                        detected_period = f"{year}"
                
                # 지표 추출
                metric_keywords = {
                    "매출액": "매출액", "매출": "매출액",
                    "영업이익": "영업이익",
                    "당기순이익": "당기순이익", "순이익": "당기순이익",
                    "부채비율": "부채비율", "유동비율": "유동비율",
                    "ROE": "ROE", "ROA": "ROA",
                    "이자보상배율": "이자보상배율",
                }
                detected_metric = None
                for keyword, metric in metric_keywords.items():
                    if keyword in user_query:
                        detected_metric = metric
                        break
                
                # 2. MCP 도구로 RAG 수치 데이터 조회
                rag_data = None
                if mcp_tools_available and mcp_financial_tool:
                    company_param = detected_company if detected_company else user_query
                    metric_param = detected_metric if detected_metric else user_query
                    
                    logger.info(f"📊 MCP 재무 도구 호출: company={company_param}, metric={metric_param}, period={detected_period}")
                    
                    mcp_result = mcp_financial_tool.invoke({
                        "company": company_param,
                        "metric": metric_param,
                        "period": detected_period
                    })
                    
                    if mcp_result and "오류" not in mcp_result and "데이터 없음" not in mcp_result and len(mcp_result) > 50:
                        logger.info(f"✅ MCP RAG 수치 데이터 조회 성공 ({len(mcp_result)}자)")
                        rag_data = mcp_result
                    else:
                        logger.warning(f"⚠️ MCP 도구 결과 없음 - 직접 RAG 사용")
                
                # MCP 실패 시 직접 RAG 사용
                if not rag_data and fs_rag_available and rag_integration:
                    logger.info("💰 직접 RAG로 수치 데이터 조회")
                    def llm_invoke(prompt: str):
                        return llm_reasoning.invoke(prompt) if llm_reasoning else llm_data.invoke(prompt)
                    
                    answer, success = rag_integration.generate_rag_response(
                        query=user_query,
                        llm_invoke=llm_invoke
                    )
                    
                    if success and answer:
                        return _clean_markdown(_remove_repetitions(answer))
                    return "죄송합니다. 재무 데이터를 찾을 수 없습니다."
                
                # 3. LLM이 RAG 수치 기반으로 답변 생성
                financial_prompt = f"""당신은 재무 분석 전문가입니다. 아래 재무 데이터를 바탕으로 질문에 답변하세요.

[재무 데이터 (RAG에서 가져온 수치)]
{rag_data}

[질문]
{user_query}

[답변 규칙]
1. 재무 데이터에 있는 수치를 정확히 사용하세요.
2. 수치를 해석하고 컨텍스트를 제공하세요.
3. 간결하게 핵심만 답변하세요 (2-3문장 권장).
4. 초보자도 이해하기 쉽게 설명하세요.

답변:"""
                
                response = llm_reasoning.invoke(financial_prompt) if llm_reasoning else llm_data.invoke(financial_prompt)
                answer = response.content if hasattr(response, 'content') else str(response)
                
                # <reasoning> 태그 및 도구 호출 관련 텍스트 제거
                if answer:
                    import re
                    answer = re.sub(r'<reasoning>.*?</reasoning>', '', answer, flags=re.DOTALL | re.IGNORECASE)
                    answer = re.sub(r'&lt;reasoning&gt;.*?&lt;/reasoning&gt;', '', answer, flags=re.DOTALL | re.IGNORECASE)
                    answer = answer.strip()
                
                return _clean_markdown(_remove_repetitions(answer))
                
            except Exception as e:
                logger.error(f"🚨 재무 질문 처리 실패: {e}")
                import traceback
                logger.exception(traceback.format_exc())
                return "죄송합니다. 재무 데이터를 처리하는 중 오류가 발생했습니다."
        
        # === 뉴스 질문 처리: MCP 뉴스 DB 본문 조회 → LLM 답변 생성 + URL 명시 ===
        if is_news:
            logger.info("📰 뉴스 질문 감지 - MCP 뉴스 DB 본문 조회")
            
            try:
                if not mcp_tools_available or not mcp_latest_news_tool or not mcp_news_tool:
                    return "죄송합니다. 뉴스 데이터를 가져올 수 없습니다."
                
                # 1. 키워드 추출 (기업명)
                company_patterns = [
                    "삼성전자", "SK하이닉스", "LG전자", "카카오", "네이버", "현대차", "기아",
                    "POSCO", "포스코", "셀트리온", "아모레퍼시픽", "LG화학", "SK텔레콤",
                    "KT", "LG유플러스", "한화", "롯데", "신세계", "이마트"
                ]
                
                detected_keyword = None
                for company in company_patterns:
                    if company in user_query:
                        detected_keyword = company
                        break
                
                # 2. 최신 뉴스인지 확인
                latest_keywords = ["오늘", "최신", "최근", "주요"]
                is_latest = any(keyword in user_query for keyword in latest_keywords)
                
                # 3. MCP 도구로 뉴스 본문 조회
                if is_latest or not detected_keyword:
                    logger.info(f"📰 최신 뉴스 조회: keyword={detected_keyword}")
                    news_result = mcp_latest_news_tool.invoke({
                        "limit": 10,
                        "keyword": detected_keyword
                    })
                else:
                    logger.info(f"📰 키워드 뉴스 조회: keyword={detected_keyword}")
                    news_result = mcp_news_tool.invoke({
                        "keyword": detected_keyword,
                        "limit": 10
                    })
                
                if not news_result or "오류" in news_result or "데이터 없음" in news_result:
                    return "죄송합니다. 뉴스를 찾을 수 없습니다."
                
                logger.info(f"✅ 뉴스 데이터 수신: {len(news_result)}자")
                
                # 4. 뉴스 데이터 길이 제한 (프롬프트 길이 고려)
                if len(news_result) > 3000:
                    news_result = news_result[:3000] + "\n[... 중략 ...]"
                
                # 5. LLM이 뉴스 본문 기반으로 답변 생성
                news_prompt = f"""당신은 금융 전문가입니다. 아래 뉴스 기사 본문을 바탕으로 요약 정보를 제공하세요.

[뉴스 데이터 (DB에서 가져온 기사 본문)]
{news_result}

[질문]
{user_query}

[중요]
- 기사 본문(body)을 꼼꼼히 읽고 분석하세요.
- 각 기사의 URL은 [제목](URL) 형식으로 포함하세요.
- 사용자가 보기 편하게 줄바꿈을 꼭 하세요.

[답변 형식 - 반드시 줄바꿈 포함]
본문 기반 요약(2~3문장)

[기사 제목](기사 URL)

[중요 - 줄바꿈 규칙]
1. 각 섹션 사이에는 반드시 빈 줄을 넣으세요.
2. 리스트 항목(-) 다음에는 반드시 줄바꿈을 하세요.
3. 가독성을 위해 적절한 줄바꿈을 사용하세요.

답변:"""
                
                response = llm_reasoning.invoke(news_prompt) if llm_reasoning else llm_data.invoke(news_prompt)
                answer = response.content if hasattr(response, 'content') else str(response)
                
                # 도구 호출 관련 텍스트 제거
                if answer:
                    import re
                    answer = re.sub(r'<reasoning>.*?</reasoning>', '', answer, flags=re.DOTALL | re.IGNORECASE)
                    answer = re.sub(r'\{[^}]*"limit"[^}]*"keyword"[^}]*\}', '', answer)
                    answer = answer.strip()
                
                if not answer or len(answer.strip()) < 50:
                    return f"죄송합니다. 뉴스 분석 중 오류가 발생했습니다.\n\n참고 뉴스:\n{news_result[:500]}..."
                
                # 뉴스 답변 포맷팅 (줄바꿈 개선)
                formatted = _format_news_response(answer)
                cleaned = _clean_markdown(_remove_repetitions(formatted), preserve_links=True)
                return cleaned
                
            except Exception as e:
                logger.error(f"🚨 뉴스 질문 처리 실패: {e}")
                import traceback
                logger.exception(traceback.format_exc())
                return "죄송합니다. 뉴스 데이터를 처리하는 중 오류가 발생했습니다."
        
        # === 재무 추론 질문 처리 ===
        # 위에서 이미 모든 재무 질문을 RAG + 웹 검색으로 처리하므로 중복 제거
        
        # === MCP 도구를 통한 자동 도구 선택 (일반 질문) ===
        # 재무 질문이 아닌 경우에만 Agent가 자동으로 도구 선택
        if mcp_tools_available:
            logger.info("🔧 MCP 도구 사용 가능 - Agent가 자동으로 도구 선택")
            # Agent가 질문을 분석하고 사용 가능한 도구 중에서 적절한 것을 선택
        
        # === RAG 관련 로직 (MCP 도구가 없을 때만 폴백) ===
        # 재무 질문은 위에서 이미 처리했으므로, 여기는 MCP가 없을 때만 실행
        # (재무 질문은 위에서 이미 처리했으므로 중복 제거)
        
        # === 웹 검색 기반 답변 (LangGraph Agent + Llama 3.2 11B) ===
        logger.info("🌐 웹 검색 기반 답변 생성 (Llama 3.2 11B)")
        
        try:
            # 일반 질문용 시스템 프롬프트 (도구 사용 가이드 포함)
            tool_guidance = ""
            if mcp_tools_available:
                tool_guidance = """
[중요: 도구 사용 필수]

질문에 답변하기 전에 반드시 적절한 도구를 먼저 사용하세요. 도구 없이 직접 답변하지 마세요.

[사용 가능한 도구]

1. **search_financial_data_tool**: 기업의 재무 데이터 검색
   - 언제 사용: 질문에 회사명 + 재무 지표가 포함된 경우
   - 예시 질문: 
     * "삼성전자 2022년 4분기 당기순이익" → search_financial_data_tool(company="삼성전자", metric="당기순이익", period="2022 Q4")
     * "SK하이닉스 매출액" → search_financial_data_tool(company="SK하이닉스", metric="매출액")
   - 파라미터: company (회사명), metric (지표: 매출액/영업이익/당기순이익/부채비율 등), period (기간, 선택)

2. **get_latest_news_tool**: DB에 저장된 최신 뉴스 조회
   - 언제 사용: "최신 뉴스", "오늘 뉴스", "최근 소식", "주요 뉴스" 등의 질문
   - 예시 질문:
     * "오늘 주요 뉴스 알려줘" → get_latest_news_tool(limit=5~10)
     * "최신 뉴스 5개" → get_latest_news_tool(limit=5)
   - 파라미터: limit (뉴스 개수, 권장: 5~10), keyword (필터링할 키워드, 선택)

3. **search_news_by_keyword_tool**: DB에 저장된 특정 키워드/기업 뉴스 검색
   - 언제 사용: 특정 회사명이나 산업 키워드와 "뉴스", "기사", "소식" 등의 단어가 포함된 질문
   - 예시 질문:
     * "삼성전자 최근 뉴스 알려줘" → search_news_by_keyword_tool(keyword="삼성전자", limit=5~10)
     * "SK하이닉스 최근 7일 뉴스" → search_news_by_keyword_tool(keyword="SK하이닉스", days=7, limit=10)
     * "반도체 산업 최신 소식" → search_news_by_keyword_tool(keyword="반도체", limit=10)
   - 파라미터: keyword (검색할 키워드/기업명), limit (뉴스 개수, 권장: 5~10), days (최근 N일, 선택)

4. **get_company_list_tool**: 사용 가능한 기업 목록 조회
   - 언제 사용: "어떤 기업 데이터가 있나요?" 같은 질문

5. **tavily_search_tool**: 웹 검색
   - 언제 사용: DB 뉴스 도구로 답변할 수 없는 일반 질문, 시장 분석 등
   - 주의: 뉴스 질문은 먼저 get_latest_news_tool 또는 search_news_by_keyword_tool을 사용하세요.

[도구 사용 절차]
1. 질문을 분석하세요
2. 질문 유형에 맞는 도구를 선택하세요 (뉴스 질문은 DB 뉴스 도구 우선)
3. 도구를 호출하세요
4. 도구 결과를 바탕으로 답변을 생성하세요

[예시]
사용자: "오늘 주요 뉴스 알려줘"
→ 1단계: 질문 분석 → 최신 뉴스 조회 필요
→ 2단계: get_latest_news_tool(limit=10) 호출
→ 3단계: DB에서 가져온 뉴스 내용을 바탕으로 답변 생성

사용자: "삼성전자 뉴스 알려줘"
→ 1단계: 질문 분석 → 특정 기업 뉴스 검색 필요
→ 2단계: search_news_by_keyword_tool(keyword="삼성전자", limit=10) 호출
→ 3단계: DB에서 가져온 뉴스 내용을 바탕으로 답변 생성
"""
            
            general_system_prompt = f"""당신은 친절하고 간결한 AI 어시스턴트입니다. 질문에 답변하기 전에 반드시 적절한 도구를 먼저 사용하세요.

📅 오늘 날짜: {rule.today_date_str}
{tool_guidance}
[기본 원칙]
1. 항상 한국어로 답변하세요.
2. 질문에 답변하기 전에 반드시 도구를 먼저 사용하세요.
3. 도구 결과를 바탕으로 정확한 정보를 제공하세요.
4. 정보를 지어내지 마세요 (할루시네이션 금지).
5. 재무 데이터 질문은 반드시 search_financial_data_tool을 사용하세요.

[답변 스타일 - 매우 중요]
- 핵심만 간결하게 (2-3문장 권장, 최대 5문장)
- 같은 내용 반복 금지
- 불필요한 설명 생략
- 구체적인 수치를 포함하세요
- 초보자도 이해하기 쉽게, 하지만 간결하게
"""
            
            # 입력 메시지 변환 (Few-shot 예시 포함)
            input_messages = [SystemMessage(content=general_system_prompt)]
            
            # Few-shot 예시 추가 (재무 질문인 경우)
            if mcp_tools_available and fs_rag_available and rag_integration:
                is_financial = rag_integration.is_financial_query(user_query)
                if is_financial:
                    # 재무 질문에 대한 Few-shot 예시
                    # ToolMessage는 이미 파일 상단에서 import됨
                    example_messages = [
                        HumanMessage(content="삼성전자 2022년 4분기 당기순이익 알려줘"),
                        AIMessage(
                            content="",
                            tool_calls=[{
                                "name": "search_financial_data_tool",
                                "args": {
                                    "company": "삼성전자",
                                    "metric": "당기순이익",
                                    "period": "2022 Q4"
                                },
                                "id": "example_tool_call"
                            }]
                        ),
                        ToolMessage(
                            content="삼성전자 2022년 4분기 당기순이익은 23.84조원입니다.",
                            tool_call_id="example_tool_call"
                        ),
                        AIMessage(content="삼성전자 2022년 4분기 당기순이익은 23.84조원입니다.")
                    ]
                    # 예시는 첫 번째로 추가 (시스템 메시지 다음)
                    input_messages.extend(example_messages)
                    logger.info("📚 Few-shot 예시 추가 (재무 질문)")

            for msg in history:
                role = msg.get('role')
                content = msg.get('content')
                if role == 'user':
                    input_messages.append(HumanMessage(content=content))
                elif role == 'assistant':
                    input_messages.append(AIMessage(content=content))

            # 그래프 실행
            result = agent_app.invoke(
                {"messages": input_messages},
                config={"recursion_limit": 15}
            )

            # 🔍 도구 호출 확인 (디버깅용)
            tool_calls = []
            for msg in result["messages"]:
                if isinstance(msg, ToolMessage):
                    tool_calls.append({
                        "tool": getattr(msg, 'name', 'unknown'),
                        "content": str(msg.content)[:100]  # 처음 100자만
                    })
                elif hasattr(msg, 'tool_calls') and msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_calls.append({
                            "tool": tc.get('name', 'unknown'),
                            "args": str(tc.get('args', {}))[:100]
                        })
            
            if tool_calls:
                logger.info(f"🛠️ Agent가 호출한 도구: {[tc['tool'] for tc in tool_calls]}")
                for tc in tool_calls:
                    logger.debug(f"  - {tc['tool']}: {tc.get('content', tc.get('args', ''))}")
            else:
                logger.info("ℹ️ Agent가 도구를 호출하지 않음 (직접 답변)")

            # 결과 추출
            last_message = result["messages"][-1]
            content = last_message.content
            
            # content가 리스트일 경우 텍스트만 추출
            if isinstance(content, list):
                text_parts = []
                for block in content:
                    if isinstance(block, dict) and block.get('type') == 'text':
                        text_parts.append(block.get('text', ''))
                    elif isinstance(block, str):
                        text_parts.append(block)
                raw_text = "".join(text_parts)
            else:
                raw_text = str(content)
            
            # 마크다운 제거 → 반복 제거
            cleaned = _clean_markdown(raw_text)
            deduplicated = _remove_repetitions(cleaned)
            
            return deduplicated
            
        except Exception as web_error:
            logger.error(f"🚨 웹 검색 답변 실패: {web_error}")
            # 최후의 폴백: Llama로 간단한 답변 시도
            try:
                if llm_data:
                    simple_prompt = f"다음 질문에 한국어로 간단히 답변하세요 (2-3문장): {user_query}"
                    response = llm_data.invoke(simple_prompt)
                    answer = response.content if hasattr(response, 'content') else str(response)
                    logger.info("✅ Llama 폴백 답변 성공")
                    cleaned = _clean_markdown(answer)
                    deduplicated = _remove_repetitions(cleaned)
                    return deduplicated
            except Exception:
                pass
            return "죄송합니다. 현재 서버 상태가 불안정합니다. 잠시 후 다시 시도해주세요."

    except Exception as e:
        logger.exception(f"🚨 챗봇 응답 생성 중 오류: {e}")
        return "죄송합니다. 답변을 생성하는 도중 오류가 발생했습니다. 잠시 후 다시 시도해주세요."