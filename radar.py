import json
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
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.8,
        ),
    )
    try:
        data = json.loads(response.text)
        return data if isinstance(data, list) else []
    except Exception:
        return []
