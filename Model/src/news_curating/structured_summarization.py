import os
import time
import logging
import json
import re
import json_repair
from dotenv import load_dotenv

import boto3
from langchain_aws import ChatBedrock

from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, SystemMessagePromptTemplate
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from pydantic import BaseModel, Field
from langsmith import traceable
from langchain_core.exceptions import OutputParserException
from langsmith import traceable

logger = logging.getLogger(__name__)

# --- 전역 변수 ---
summary_llm = None

def load_summary_model():
    global summary_llm
    load_dotenv()

    logger.info("⏳ 기사 요약 Summary_LLM 빌드 중...")
    try:
        client = boto3.client("bedrock-runtime", region_name="us-west-2")
        
        # === 1. 데이터 조회용 LLM (Llama 3.2 11B) ===
        # 단순 재무 데이터 질문에 사용 - 빠르고 비용 효율적
        summary_llm = ChatBedrock(
            client=client,
            model_id="us.meta.llama3-2-11b-instruct-v1:0",
            model_kwargs={
                "temperature": 0.1,
                "max_gen_len": 1024,
                "top_p": 0.9
            }
        )

        logger.info("✅ 기사 요약 LLM(Llama 3.2 11B) 로드 완료")

    except Exception as e:
        logger.error(f"🚨 모델 초기화 실패: {e}")


# ---------------------------------------------------------
# 1. 데이터 구조 정의
# ---------------------------------------------------------
class StructuredSummary(BaseModel):
    """
    LLM이 기사 요약 후 최종적으로 반환해야 하는 Output 구조.
    """

    summary: str = Field(
        description=(
            "기사 핵심 내용을 3문장 이내로 요약. "
            "한 문장은 200자 초과 금지."
        )
    )

    question: str = Field(
        description=(
            "기사 내용을 기반으로 한 '참/거짓(O/X)' 형태의 질문. "
            "반드시 사실 여부를 판단할 수 있는 형태로 작성할 것. "
            "숫자나 수치를 묻는 단답형 질문 금지. "
            "예: '삼성전자가 폴더블폰 시장 점유율 1위를 기록했다.' 와 같이 "
            "맞으면 O, 틀리면 X로만 답할 수 있는 문장형 질문만 허용."
        )
    )

    answer: str = Field(
        description=(
            "question에 대한 정답을 O 또는 X로만 표기. "
            "다른 표현(예: Yes/No, True/False) 금지."
        )
    )

    background: str = Field(
        description="기사 내용을 바탕으로 question에 대한 추가 맥락 설명."
    )

    commentary: str = Field(
        description=(
            "question 문항이 왜 O 혹은 X인지 설명하는 해설. "
            "답변을 직접적으로 드러내지 말고 사실관계를 논리적으로 설명할 것."
        )
    )

    thinking_about: str = Field(
        description="기사 내용을 기반으로 한 확장적 사고를 위한 질문."
    )

# JSON 파서
parser = JsonOutputParser(pydantic_object=StructuredSummary)

# ---------------------------------------------------------
# 2. 강화된 JSON 추출 함수 (Gemini 마크다운 대응)
# ---------------------------------------------------------
def extract_json(text: str) -> str:
    """LLM 응답에서 JSON만 정교하게 추출"""
    if not text:
        return "{}"
    
    text = str(text).strip()
    
    # 1. Gemini가 자주 쓰는 마크다운 패턴들 제거
    patterns = [
        r'``````',  # ``````
        r'``````',  # ``````
        r'^.*?{', r'}[^}]*$',  # 앞뒤 텍스트 제거
        r'\\[\"\']',  # 이스케이프 문자 정리
    ]
    
    for pattern in patterns[:2]:  # 마크다운 패턴만 먼저
        text = re.sub(pattern, '', text, flags=re.DOTALL | re.MULTILINE)
    
    text = text.strip()
    
    # 2. 가장 큰 JSON 객체 추출
    try:
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            json_str = text[start_idx:end_idx+1]
            
            # 3. 간단한 JSON 유효성 검사 후 반환
            json.loads(json_str)
            return json_str
    except:
        pass
    
    return text or "{}"

# ---------------------------------------------------------
# 3. OutputFixingParser 대체 함수 (핵심!)
# ---------------------------------------------------------
def fix_json_with_llm(llm, bad_text: str, parser) -> dict:
    """JSON 파싱 실패 시 LLM으로 수정 요청 후 재파싱"""
    try:
        fix_system_prompt = """너는 JSON 형식 전문가야. 다음 텍스트를 완벽한 JSON으로 변환해줘.

규칙:
1. 반드시 유효한 JSON만 출력
2. 어떤 설명, 마크다운, 자연어 텍스트도 절대 출력하지 마
3. 다음 스키마를 정확히 따라:

{format_instructions}

잘못된 텍스트: {bad_text}

JSON:"""

        fix_prompt = PromptTemplate(
            template=fix_system_prompt.strip(),
            input_variables=["bad_text"],
            partial_variables={
                "format_instructions": parser.get_format_instructions()
            }
        )
        
        # 수정 요청 체인
        fix_chain = fix_prompt | llm | StrOutputParser()
        fixed_raw = fix_chain.invoke({"bad_text": bad_text[:2000]})  # 토큰 제한 대비
        
        # 수정된 텍스트 정리
        fixed_clean = extract_json(fixed_raw)
        
        # 최종 파싱
        return parser.parse(fixed_clean)
        
    except Exception as fix_error:
        logger.error(f"JSON 수정도 실패: {fix_error}")
        return {
            "summary": "JSON 파싱 실패",
            "background": "",
            "thinking_about": "",
            "question": "",
            "answer": "",
            "commentary": "",
            "error_msg": str(fix_error)
        }

# ---------------------------------------------------------
# 4. 개선된 메인 프롬프트 (JSON 강제)
# ---------------------------------------------------------
MAIN_PROMPT = """
You are a strict, fact-based AI Financial News Analyst.
Your ONLY task is to extract structured information from the provided news article WITHOUT adding any external knowledge, interpretation, or inference.

======================================================
[CRITICAL RULES — NO HALLUCINATION, NO INFERENCE]
======================================================
1. Absolute Factuality:
   - ALL fields MUST be derived ONLY from the [Article Body].
   - If a fact is not explicitly written in the article, you MUST NOT use it.

2. No External Knowledge:
   - Do NOT rely on training data, financial knowledge, or background information.

3. No Interpretation or Prediction:
   - You must NOT predict, interpret, or speculate beyond explicit text.

4. No Repetition:
   - Avoid reusing the same sentence structures or expressions.

5. Language:
   - ALL fields MUST be written in Korean.

6. Strict JSON:
   - Output MUST be valid JSON with NO markdown and NO extra text.

======================================================
[Field Definitions — MUST follow strictly]
======================================================

1. "summary" (string)
   - Summarize the article in EXACTLY **3 sentences**.
   - Must cover only the essential facts written in the article.
   - No interpretation, no future outlook, no added meaning.

2. "background" (string)
   - Describe only contextual information explicitly stated in the article.

3. "thinking_about" (string)
   - One sentence reflecting an economic perspective based solely on the article’s content.
   - No new information allowed.

4. "question" (string)
   - Create ONE O/X (True/False) statement.
   - MUST be:
        • Based ONLY on article facts.
        • Focused on financial markets, industrial impact, business performance, demand/supply, or structural shifts.
        • A declarative sentence, NOT a question.
        • Related to whether the event has a **positive or negative impact on the market**, as described in the article.
        • Something that can be judged O or X **only from the article**.

   [Prohibited]
   - Any numeric questions ("how much", "how many", "what percentage").
   - Any sentence requiring calculation.
   - Any speculative, predictive, or interpretative framing.
   - Any question format ("~인가?", "~했는가?").

   [Allowed]
   - You MAY include numbers only if they are directly stated and do not require calculation.
   - The statement MUST be evaluable as O or X based on the article.

5. "answer" (string)
   - MUST be exactly one character: 'O' or 'X'.

6. "commentary" (string)
   - Briefly explain the reasoning based solely on article text.
   - No additional interpretation or external knowledge.

======================================================
[OX Quiz Purpose — Strengthened for Financial Market Learning]
======================================================
- The O/X statement must reflect whether the article’s event is described as having a **positive or negative impact** on the market or industry.
   Example themes:
     • Improvement or deterioration in business performance  
     • Demand increase or decline  
     • Market environment becoming more favorable or unfavorable  
     • Supply chain strengthening or weakening  
     • Competitive advantage increasing or decreasing  
- Must strictly rely on explicit descriptions in the article.
- Only 1 question.

======================================================
[JSON Output Format]
======================================================

{{
  "summary": string,
  "background": string,
  "thinking_about": string,
  "question": string,
  "answer": string,
  "commentary": string
}}

======================================================
[Article Body]
{article_body}

JSON Output:
""".strip()

prompt = PromptTemplate(
    template=MAIN_PROMPT,
    input_variables=["article_body"],
    partial_variables={"format_instructions": parser.get_format_instructions()}
)

# --------------------------------------------------------------------
# 5. LangSmith 추적 함수 (완전 재작성)
# --------------------------------------------------------------------
@traceable(
    run_type="chain", 
    name="Single Article Summary",
    tags=["news-pipeline", "summary"],
    metadata={"module": "news_curating"}
)
def _generate_summary_for_article(llm, article_body: str, article_title: str) -> dict:
    """단일 기사 구조화 요약 생성 (강화된 에러 처리)"""
    
    chain = prompt | llm | StrOutputParser()

    max_retries = 3
    retry_count = 0
    forbidden_words = ["얼마 동안", "어떻게", "왜", "어떤", "어디서"]

    while retry_count < max_retries:
        raw_output = chain.invoke({"article_body": article_body})
        logger.info(f"📝 Raw Output (First 50 chars): {raw_output[:50]}...")

        # 2. JSON 파싱 (json_repair 라이브러리 사용)
        try:
            parsed_json = json_repair.loads(raw_output)

            # 결과 유효성 검사
            if isinstance(parsed_json, list):
                if len(parsed_json) > 0 and isinstance(parsed_json[0], dict):
                    result = parsed_json[0]
                else:
                    result = {}
            elif isinstance(parsed_json, dict):
                result = parsed_json
            else:
                result = {}

            question = result.get("question", "")
            if not question:
                raise ValueError("question is empty")
            
            if any(word in question for word in forbidden_words):
                logger.warning(f"⚠️ OX 퀴즈 질문에 금지 단어 포함: {question[:50]}")
                retry_count += 1
                continue  # 재생성 시도
            
            # 정상적으로 필터링 통과
            return result
        
        except Exception as e:
            logger.warning(f"⚠️ json_repair 실패 또는 필터링 실패 ({article_title[:20]}): {e}")
            retry_count += 1
            if retry_count >= max_retries:
                raise e
    

    # 최대 재시도 횟수 초과 시 기본값 반환
    return {
        "summary": "요약 실패",
        "background": "",
        "thinking_about": "",
        "question": "",
        "answer": "X",
        "commentary": "",
        "error_msg": "OX 퀴즈 질문 생성 실패"
    }




def make_structured_summary(articles: list[dict]) -> list[dict]:
    global summary_llm

    if summary_llm is None:
        load_summary_model()
        if summary_llm is None:
            logger.error("🚨 모델 로드 실패")
            return articles

    for article in articles:
        title = article.get('title', 'Unknown')
        body = article.get('body')

        if not body:
            logger.warning(f"⏭️ 본문 없음: {title[:30]}")
            continue

        logger.info(f"🔄 구조화 요약 생성: {title[:30]}...")

        try:
            structured_data = _generate_summary_for_article(
                summary_llm, 
                body, 
                title
            )
            
            article.update(structured_data)
            logger.info(f"  -> ✅ 완료: {title[:30]}")
            
        except Exception as e:
            logger.error(f"  -> ❌ 최종 실패: {e}")
            article.update({
                "summary": "요약 실패",
                "background": "",
                "thinking_about": "",
                "question": "",
                "answer": "X",
                "commentary": "",
                "error_msg": str(e)
            })
        
        time.sleep(2)  # API 제한 고려

    return articles
