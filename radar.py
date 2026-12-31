import json
import time
from datetime import datetime
from google import genai
from google.genai import types

def get_daily_topics(api_key: str) -> list[dict]:
    client = genai.Client(api_key=api_key)
    today_str = datetime.now().strftime("%Y년 %m월 %d일")

    prompt = f"""
오늘은 {today_str}입니다.
유튜브 '수호천사' 스타일(10~15분 분량, 몰입형 경제·스토리텔링 해설) 채널의 수석 기획자입니다.
오늘 검색 유입과 알고리즘 추천에 가장 유리한 추천 주제 3가지를 JSON 배열로 제안하세요.

반드시 아래 3가지 카테고리를 1개씩 포함하세요:
1. "이슈/트렌드": 최근 뜨거운 경제·금융·기업 이슈 (큰 이슈가 없으면 현재 시기에 곧 검색할 시즌·캘린더 키워드로 대체)
2. "스토리/심층": 날짜와 무관하게 꾸준히 조회되는 기업 흥망성쇠, 역사적 금융 사건, 숨겨진 비즈니스 모델
3. "실용/교차": 높은 RPM을 부르는 생활경제, AI·테크 변화, 직장인 재테크 심리

각 항목 키: category, title, hook, reason, angle
"""

    # 1순위 모델이 바쁘면(ServerError) 자동으로 예비 모델로 전환
    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash"]
    last_error = None

    for model_name in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.8,
                    ),
                )
                data = json.loads(response.text)
                if isinstance(data, list) and len(data) > 0:
                    return data
            except Exception as e:
                last_error = e
                time.sleep(2)  # 2초 쉬었다가 재시도

    raise RuntimeError(f"구글 AI 서버가 잠시 혼잡합니다. 잠시 후 다시 눌러주세요. (원인: {last_error})")
