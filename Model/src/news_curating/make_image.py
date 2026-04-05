import base64
import boto3
import json
import os
import random

# AWS Bedrock 클라이언트 설정
client = boto3.client("bedrock-runtime", region_name="us-west-2")
model_id = "amazon.titan-image-generator-v1"

def generate_anime_style_prompt(news_summary_en):
    """
    뉴스 요약문을 바탕으로 애니메이션 스타일의 프롬프트를 생성합니다.
    주의: Titan 모델 성능을 위해 news_summary_en은 영어로 입력되는 것을 권장합니다.
    """
    # 1. 스타일 정의 (애니메이틱, 만화, 웹툰 스타일)
    style_keywords = (
        "Anime style, Manhwa style, highly detailed 2D animation, "
        "cel shaded, vibrant colors, dynamic composition, "
        "concept art, digital painting, sharp focus, 4k resolution"
    )
    
    # 2. 분위기 및 배경 설정 (기업 뉴스에 어울리는 배경)
    atmosphere = (
        "Futuristic city background, business atmosphere, "
        "technological innovation, glowing lights, hopeful mood"
    )
    
    # 3. 최종 프롬프트 조합
    # 뉴스 내용을 중심에 두고 스타일을 입힙니다.
    final_prompt = f"{style_keywords}. A scene depicting: {news_summary_en}. {atmosphere}"
    
    return final_prompt

def save_image(base64_image_data, output_dir="model/src/news_curating/image"):
    """생성된 이미지를 디렉토리에 저장합니다."""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 파일명 중복 방지 로직
    i = 1
    while os.path.exists(os.path.join(output_dir, f"news_image_{i}.png")):
        i += 1
    
    image_path = os.path.join(output_dir, f"news_image_{i}.png")
    
    image_bytes = base64.b64decode(base64_image_data)
    with open(image_path, "wb") as file:
        file.write(image_bytes)
    
    return image_path

def generate_news_image(news_summary):
    # 1. 프롬프트 생성
    prompt_text = generate_anime_style_prompt(news_summary)
    
    # [수정] 부정 프롬프트 순화 (신체 훼손 등 필터 걸릴만한 단어 제거)
    negative_prompt = (
        "photorealistic, 3d render, realistic, low quality, "
        "distorted, blurry, text, watermark, signature, ugly, "
        "bad anatomy" 
    )

    seed = random.randint(0, 2147483647)

    # 2. 요청 본문 구성
    request_body = json.dumps({
        "taskType": "TEXT_IMAGE",
        "textToImageParams": {
            "text": prompt_text,
            "negativeText": negative_prompt  # 부정 프롬프트 추가
        },
        "imageGenerationConfig": {
            "numberOfImages": 1,
            "quality": "standard", 
            "height": 1024,        
            "width": 1024,
            "cfgScale": 8.0,       
            "seed": seed,
        },
    })

    print(f"Generating image with prompt: {prompt_text[:100]}...")

    try:
        # 3. 모델 호출
        response = client.invoke_model(
            modelId=model_id,
            body=request_body,
            accept="application/json",
            contentType="application/json"
        )
        
        # 4. 결과 처리
        model_response = json.loads(response["body"].read())
        base64_image_data = model_response["images"][0]
        
        saved_path = save_image(base64_image_data)
        print(f"✅ Success! Image saved to: {saved_path}")
        
    except Exception as e:
        print(f"❌ Error generating image: {e}")

if __name__ == "__main__":
    # [수정] 테스트용 뉴스 요약에서 'Samsung SDI' 같은 구체적 브랜드명 제거 -> 일반 명사화
    # Titan 모델은 상표권 문제로 브랜드명을 입력하면 차단하는 경우가 많습니다.
    test_summary = "Three major battery companies competing in a large-scale energy storage system (ESS) bidding market. A leading tech company has an advantage in production and safety."
    
    generate_news_image(test_summary)