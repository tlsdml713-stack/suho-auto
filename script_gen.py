import json
import time
from google import genai
from google.genai import types

def generate_full_script(api_key: str, topic: dict) -> dict:
    """선택한 주제로 10~15분 분량(약 4,500~6,000자)의 대본 + 컷별 연출/자막 위치 JSON을 생성합니다."""
    client = genai.Client(api_key=api_key)

    prompt = f"""
당신은 유튜브 '수호천사' 스타일(10~15분 분량, 몰입형 경제·스토리텔링 해설)의 수석 방송작가이자 영상 디렉터입니다.
아래 주제로 **실제 고품질 TTS(ElevenLabs/Typecast)에 바로 넣을 수 있는 대본**과 **장면별 시각·자막 연출 설계도**를 JSON으로 작성하세요.

[선택된 주제]
- 카테고리: {topic.get('category', '')}
- 가제목: {topic.get('title', '')}
- 오프닝 훅: {topic.get('hook', '')}
- 핵심 관점: {topic.get('angle', '')}

[필수 연출 규칙]
1. **구어체 & 호흡 가공 (AI 티 제거):**
   - 딱딱한 문어체("~하였습니다") 대신 자연스럽게 말하는 톤("~했죠", "~인 겁니다", "그런데 여기서 반전이 있습니다.")을 사용하세요.
   - 중요한 반전이나 강조 앞에는 쉼표(,)나 말줄임표(...)로 호흡(정적)을 넣어주세요.
2. **화면 타입 3단 하이브리드 배분 (`visual_type`):**
   - `video`: 도입부 훅, 클라이맥스 등 핵심 장면 (2~3개만 배치해 제작비 방어)
   - `image`: 본문 스토리텔링용 다큐 일러스트 (전체 55% 내외)
   - `card`: 숫자, 비교, 핵심 요약 인포그래픽 카드 (전체 30% 내외)
3. **자막 자율 위치 (`subtitle_layout`):**
   - `bottom`: 일반 와이드/풍경 컷 (하단 중앙)
   - `right`: 좌측에 인물·오브젝트가 있는 컷 (우측 중앙)
   - `left`: 우측에 인물·오브젝트가 있는 컷 (좌측 중앙)
   - `center_card`: 인포그래픽/숫자 강조 컷 (상단 타이틀 + 중앙 수치)
4. **분량:** 5~6개 챕터, 총 20~24개 씬(Scene)으로 구성해 10~15분 몰입형 흐름이 나오도록 작성하세요.

반드시 아래 JSON 구조로만 응답하세요:
{{
  "video_title": "최종 추천 제목",
  "estimated_minutes": 12,
  "thumbnail_texts": ["썸네일 문구 1(2~3단어)", "썸네일 문구 2", "썸네일 문구 3"],
  "scenes": [
    {{
      "scene_id": 1,
      "chapter": "챕터 제목",
      "visual_type": "video",
      "subtitle_layout": "bottom",
      "narration": "자연스러운 구어체 내레이션 텍스트 (쉼표·호흡 포함)",
      "highlight_keywords": ["강조할 키워드1", "숫자/핵심어2"],
      "visual_prompt": "dark cinematic documentary illustration style, English description of the scene, no text"
    }}
  ]
}}
"""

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
                        temperature=0.7,
                    ),
                )
                data = json.loads(response.text)
                if isinstance(data, dict) and "scenes" in data:
                    return data
            except Exception as e:
                last_error = e
                time.sleep(2)

    raise RuntimeError(f"대본 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요. (원인: {last_error})")
