"""
MCP 서버 메인 (표준 MCP 프로토콜)

재무 데이터 및 포트폴리오 분석 도구를 제공하는 MCP 서버입니다.
JSON-RPC 2.0 프로토콜을 사용합니다.
"""

import json
import sys
import os
import logging
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import asyncio

from tools import search_financial_data, get_company_list
from tools.portfolio import analyze_portfolio_mcp
from tools.news import search_news_by_keyword, get_latest_news

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI 앱 (SSE 전송 방식용)
app = FastAPI(
    title="MCP Server",
    description="재무 데이터 및 포트폴리오 분석 도구를 제공하는 MCP 서버 (표준 MCP 프로토콜)",
    version="0.2.0"
)


# === JSON-RPC 2.0 메시지 처리 ===

class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 요청"""
    jsonrpc: str = "2.0"
    id: Any
    method: str
    params: Optional[Dict[str, Any]] = None


class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 응답"""
    jsonrpc: str = "2.0"
    id: Any
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None


class JSONRPCError(BaseModel):
    """JSON-RPC 2.0 에러"""
    code: int
    message: str
    data: Optional[Any] = None


# === MCP 핸들러 ===

def handle_initialize(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """MCP 서버 초기화"""
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "tools": {}
        },
        "serverInfo": {
            "name": "financial-mcp-server",
            "version": "0.2.0"
        }
    }


def handle_tools_list() -> Dict[str, Any]:
    """사용 가능한 도구 목록 반환"""
    return {
        "tools": [
            {
                "name": "search_financial_data",
                "description": "기업의 재무 데이터를 RAG로 검색합니다",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "company": {
                            "type": "string",
                            "description": "회사명 (예: 삼성전자)"
                        },
                        "metric": {
                            "type": "string",
                            "description": "지표 (예: 매출액, 영업이익)"
                        },
                        "period": {
                            "type": "string",
                            "description": "기간 (예: 2024 Q2)",
                            "nullable": True
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "검색 결과 수",
                            "default": 5,
                            "minimum": 1,
                            "maximum": 20
                        }
                    },
                    "required": ["company", "metric"]
                }
            },
            {
                "name": "get_company_list",
                "description": "사용 가능한 기업 목록을 반환합니다",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "analyze_portfolio",
                "description": "포트폴리오를 분석하고 AI 추천을 생성합니다",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "total_value": {
                            "type": "number",
                            "description": "총 평가금액"
                        },
                        "return_rate": {
                            "type": "number",
                            "description": "현재 수익률 (%)"
                        },
                        "portfolio_return": {
                            "type": "number",
                            "description": "백테스팅 포트폴리오 수익률 (%)"
                        },
                        "market_return": {
                            "type": "number",
                            "description": "시장 수익률 (%)"
                        },
                        "max_drawdown": {
                            "type": "number",
                            "description": "최대 낙폭 (%)"
                        },
                        "market_drawdown": {
                            "type": "number",
                            "description": "시장 최대 낙폭 (%)"
                        },
                        "initial_value": {
                            "type": "number",
                            "description": "초기 투자금",
                            "default": 10000000
                        },
                        "period_years": {
                            "type": "integer",
                            "description": "백테스팅 기간 (년)",
                            "default": 2
                        },
                        "holdings": {
                            "type": "array",
                            "description": "보유 종목 리스트",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "weight": {"type": "number"},
                                    "return_rate": {"type": "number"},
                                    "sector": {"type": "string"},
                                    "current_amount": {"type": "number"}
                                }
                            }
                        },
                        "available_assets": {
                            "type": "array",
                            "description": "투자 가능한 종목 목록",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "asset_code": {"type": "string"},
                                    "asset_name": {"type": "string"},
                                    "asset_type": {"type": "string"},
                                    "sector": {"type": "string"}
                                }
                            }
                        }
                    },
                    "required": ["total_value", "return_rate", "portfolio_return", "market_return", "max_drawdown", "market_drawdown"]
                }
            },
            {
                "name": "search_news_by_keyword",
                "description": "키워드(기업명)로 관련 뉴스를 검색합니다",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "검색할 키워드/기업명 (예: 삼성전자, 반도체)"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "반환할 최대 뉴스 개수",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50
                        },
                        "days": {
                            "type": "integer",
                            "description": "최근 N일 이내 뉴스만 조회",
                            "nullable": True,
                            "minimum": 1,
                            "maximum": 365
                        }
                    },
                    "required": ["keyword"]
                }
            },
            {
                "name": "get_latest_news",
                "description": "최신 뉴스를 조회합니다",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "반환할 최대 뉴스 개수",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50
                        },
                        "keyword": {
                            "type": "string",
                            "description": "필터링할 키워드/기업명 (선택)",
                            "nullable": True
                        }
                    }
                }
            }
        ]
    }


def handle_tools_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """도구 호출"""
    try:
        if tool_name == "search_financial_data":
            result = search_financial_data(
                company=arguments.get("company"),
                metric=arguments.get("metric"),
                period=arguments.get("period"),
                top_k=arguments.get("top_k", 5)
            )
            # MCP 형식으로 변환
            return {
                "content": [
                    {
                        "type": "text",
                        "text": result.get("data", "") or result.get("error", "데이터 없음")
                    }
                ],
                "isError": result.get("status") == "error"
            }
        
        elif tool_name == "get_company_list":
            result = get_company_list()
            companies = result.get("companies", [])
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(companies, ensure_ascii=False)
                    }
                ],
                "isError": result.get("status") == "error"
            }
        
        elif tool_name == "analyze_portfolio":
            result = analyze_portfolio_mcp(
                total_value=arguments.get("total_value"),
                return_rate=arguments.get("return_rate"),
                portfolio_return=arguments.get("portfolio_return"),
                market_return=arguments.get("market_return"),
                max_drawdown=arguments.get("max_drawdown"),
                market_drawdown=arguments.get("market_drawdown"),
                initial_value=arguments.get("initial_value", 10000000),
                period_years=arguments.get("period_years", 2),
                holdings=arguments.get("holdings"),
                available_assets=arguments.get("available_assets")
            )
            return {
                "content": [
                    {
                        "type": "text",
                        "text": result.get("data", "") or result.get("error", "데이터 없음")
                    }
                ],
                "isError": result.get("status") == "error"
            }
        
        elif tool_name == "search_news_by_keyword":
            result = search_news_by_keyword(
                keyword=arguments.get("keyword"),
                limit=arguments.get("limit", 10),
                days=arguments.get("days")
            )
            # 뉴스 목록을 간결하고 구조화된 형식으로 포맷팅
            if result.get("status") == "success" and result.get("news"):
                news_list = result.get("news", [])
                # 최대 5개까지만 상세 정보 포함 (너무 길어지지 않도록)
                max_detailed = min(5, len(news_list))
                
                news_items = []
                for i, news in enumerate(news_list[:max_detailed]):
                    title = news.get('title', '제목 없음')
                    summary = news.get('summary', '')
                    body = news.get('body', '')
                    url = news.get('url', '')
                    created_at = news.get('created_at', '')
                    
                    # 날짜 포맷팅 (ISO 형식이면 간단하게)
                    if created_at:
                        try:
                            if isinstance(created_at, str) and 'T' in created_at:
                                date_part = created_at.split('T')[0]
                                created_at = date_part
                        except:
                            pass
                    
                    # URL을 클릭 가능한 마크다운 링크 형식으로 변환
                    title_with_link = f"[{title}]({url})" if url else title
                    item = f"【{i+1}】 {title_with_link}\n"
                    if created_at:
                        item += f"📅 {created_at}\n"
                    if summary:
                        item += f"📝 요약: {summary}\n"
                    # 기사 전체 내용 포함 (LLM이 참고할 수 있도록)
                    if body:
                        item += f"📄 기사 내용:\n{body}\n"
                    
                    news_items.append(item)
                
                # 나머지 뉴스는 제목만 나열 (링크 포함)
                if len(news_list) > max_detailed:
                    remaining = news_list[max_detailed:]
                    news_items.append(f"\n[추가 뉴스 {len(remaining)}개]")
                    for i, news in enumerate(remaining[:5], start=max_detailed+1):
                        title = news.get('title', '제목 없음')
                        url = news.get('url', '')
                        # URL을 클릭 가능한 마크다운 링크 형식으로 변환
                        title_with_link = f"[{title}]({url})" if url else title
                        item = f"【{i}】 {title_with_link}"
                        news_items.append(item)
                
                news_text = "\n\n".join(news_items)
                
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"📰 '{result.get('keyword')}' 관련 뉴스 {result.get('total', 0)}개 (상세 {max_detailed}개):\n\n{news_text}\n\n💡 위 뉴스 내용을 바탕으로 투자 인사이트를 제공해주세요."
                        }
                    ],
                    "isError": False
                }
            else:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": result.get("error", "뉴스를 찾을 수 없습니다.")
                        }
                    ],
                    "isError": result.get("status") == "error"
                }
        
        elif tool_name == "get_latest_news":
            result = get_latest_news(
                limit=arguments.get("limit", 10),
                keyword=arguments.get("keyword")
            )
            # 뉴스 목록을 간결하고 구조화된 형식으로 포맷팅
            if result.get("status") == "success" and result.get("news"):
                news_list = result.get("news", [])
                # 최대 5개까지만 상세 정보 포함 (너무 길어지지 않도록)
                max_detailed = min(5, len(news_list))
                
                news_items = []
                for i, news in enumerate(news_list[:max_detailed]):
                    title = news.get('title', '제목 없음')
                    summary = news.get('summary', '')
                    body = news.get('body', '')
                    url = news.get('url', '')
                    keyword = news.get('keyword', '')
                    created_at = news.get('created_at', '')
                    
                    # 날짜 포맷팅 (ISO 형식이면 간단하게)
                    if created_at:
                        try:
                            if isinstance(created_at, str) and 'T' in created_at:
                                date_part = created_at.split('T')[0]
                                created_at = date_part
                        except:
                            pass
                    
                    # URL을 클릭 가능한 마크다운 링크 형식으로 변환
                    title_with_link = f"[{title}]({url})" if url else title
                    item = f"【{i+1}】 {title_with_link}\n"
                    if keyword:
                        item += f"🏷️ 키워드: {keyword}\n"
                    if created_at:
                        item += f"📅 {created_at}\n"
                    if summary:
                        item += f"📝 요약: {summary}\n"
                    # 기사 전체 내용 포함 (LLM이 참고할 수 있도록)
                    if body:
                        item += f"📄 기사 내용:\n{body}\n"
                    
                    news_items.append(item)
                
                # 나머지 뉴스는 제목만 나열 (링크 포함)
                if len(news_list) > max_detailed:
                    remaining = news_list[max_detailed:]
                    news_items.append(f"\n[추가 뉴스 {len(remaining)}개]")
                    for i, news in enumerate(remaining[:5], start=max_detailed+1):
                        title = news.get('title', '제목 없음')
                        url = news.get('url', '')
                        # URL을 클릭 가능한 마크다운 링크 형식으로 변환
                        title_with_link = f"[{title}]({url})" if url else title
                        item = f"【{i}】 {title_with_link}"
                        news_items.append(item)
                
                news_text = "\n\n".join(news_items)
                
                keyword_text = f" (키워드: {arguments.get('keyword')})" if arguments.get('keyword') else ""
                
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"📰 최신 뉴스 {result.get('total', 0)}개{keyword_text} (상세 {max_detailed}개):\n\n{news_text}\n\n💡 위 뉴스 내용을 바탕으로 투자 인사이트를 제공해주세요."
                        }
                    ],
                    "isError": False
                }
            else:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": result.get("error", "뉴스를 찾을 수 없습니다.")
                        }
                    ],
                    "isError": result.get("status") == "error"
                }
        
        else:
            raise ValueError(f"Unknown tool: {tool_name}")
            
    except Exception as e:
        logger.error(f"Tool call failed: {e}")
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"오류: {str(e)}"
                }
            ],
            "isError": True
        }


def handle_jsonrpc_request(request: JSONRPCRequest) -> JSONRPCResponse:
    """JSON-RPC 2.0 요청 처리"""
    try:
        method = request.method
        params = request.params or {}
        
        if method == "initialize":
            result = handle_initialize(params)
        elif method == "tools/list":
            result = handle_tools_list()
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            result = handle_tools_call(tool_name, arguments)
        else:
            raise ValueError(f"Unknown method: {method}")
        
        return JSONRPCResponse(
            id=request.id,
            result=result
        )
        
    except Exception as e:
        logger.error(f"Request handling failed: {e}")
        return JSONRPCResponse(
            id=request.id,
            error={
                "code": -32603,
                "message": str(e)
            }
        )


# === HTTP 엔드포인트 (SSE 전송 방식) ===

@app.get("/")
def root():
    """루트 경로 - 서버 정보 반환"""
    return {
        "service": "MCP Server",
        "version": "0.2.0",
        "protocol": "MCP 2024-11-05",
        "endpoints": {
            "health": "/health",
            "mcp": "/mcp (POST)"
        },
        "description": "재무 데이터 및 포트폴리오 분석 도구를 제공하는 MCP 서버"
    }


@app.post("/mcp")
async def mcp_endpoint(request: JSONRPCRequest):
    """
    MCP JSON-RPC 2.0 엔드포인트 (SSE 방식)
    """
    response = handle_jsonrpc_request(request)
    return response.model_dump(exclude_none=True)


@app.get("/health")
def health_check():
    """서버 상태 확인"""
    return {"status": "ok", "service": "mcp-server", "protocol": "MCP 2024-11-05"}


# === stdio 전송 방식 (선택적) ===

def run_stdio_server():
    """
    stdio 방식으로 MCP 서버 실행
    Claude Desktop 등에서 사용
    """
    logger.info("MCP Server (stdio) 시작...")
    
    for line in sys.stdin:
        try:
            request_data = json.loads(line.strip())
            request = JSONRPCRequest(**request_data)
            response = handle_jsonrpc_request(request)
            print(json.dumps(response.model_dump(exclude_none=True)))
            sys.stdout.flush()
        except json.JSONDecodeError as e:
            error_response = JSONRPCResponse(
                id=None,
                error={
                    "code": -32700,
                    "message": "Parse error",
                    "data": str(e)
                }
            )
            print(json.dumps(error_response.model_dump(exclude_none=True)))
            sys.stdout.flush()
        except Exception as e:
            logger.error(f"stdio server error: {e}")


if __name__ == "__main__":
    import sys
    
    # stdio 모드로 실행 (환경 변수로 제어)
    if os.getenv("MCP_MODE") == "stdio":
        run_stdio_server()
    else:
        # HTTP/SSE 모드로 실행
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=8090)
