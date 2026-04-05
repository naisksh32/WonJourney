import boto3
import json
from botocore.exceptions import ClientError

# 1. 클라이언트 설정
client = boto3.client("bedrock-runtime", region_name="us-west-2")

# 2. 모델 ID 설정 (Inference Profile ID 사용)
model_id = "us.meta.llama3-2-11b-instruct-v1:0"

# 3. 시스템 프롬프트 설정 (페르소나 정의)
system_message = "너는 금융을 잘 다루는 은행원이야. 모든 질문에 대해서는 금융과 관련하게 대답해."

# 4. 대화 기록 초기화 (Llama 3 포맷 시작)
# 시스템 메시지는 맨 처음에 한 번만 정의합니다.
conversation_history = f"""
<|begin_of_text|><|start_header_id|>system<|end_header_id|>
{system_message}
<|eot_id|>
"""

print("=== AI 은행원과의 대화 (종료하려면 'exit' 또는 'q' 입력) ===")

while True:
    # 5. 사용자 입력 받기
    user_input = input("\n사용자(User): ")
    
    # 종료 조건
    if user_input.lower() in ["exit", "quit", "q"]:
        print("대화를 종료합니다.")
        break
    
    # 6. 사용자 입력을 대화 기록에 추가
    # Llama 3의 user 포맷을 지켜서 추가합니다.
    conversation_history += f"""
<|start_header_id|>user<|end_header_id|>
{user_input}
<|eot_id|>
<|start_header_id|>assistant<|end_header_id|>
"""

    # 7. 요청 페이로드 구성
    native_request = {
        "prompt": conversation_history, # 누적된 전체 대화 기록을 보냄
        "max_gen_len": 512,
        "temperature": 0.2,
    }
    
    request = json.dumps(native_request)

    try:
        # 8. 모델 호출
        response = client.invoke_model(modelId=model_id, body=request)
        
        # 응답 디코딩
        model_response = json.loads(response["body"].read())
        assistant_response = model_response["generation"]
        
        # 9. AI 응답 출력
        print(f"은행원(AI): {assistant_response}")
        
        # 10. ***중요*** AI의 응답도 대화 기록에 추가해야 다음 턴에서 기억함
        conversation_history += f"{assistant_response}<|eot_id|>"

    except (ClientError, Exception) as e:
        print(f"ERROR: {e}")
        # 에러가 나도 대화가 끊기지 않도록 continue 처리 가능