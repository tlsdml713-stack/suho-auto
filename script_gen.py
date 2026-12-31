import json
import re
from google import genai
from google.genai import types


def _extract_json(text: str):
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def generate_full_script(api_key: str, topic: dict) -> dict:
    """
    1단계: 5개 챕터 목차 설계
    2단계: 챕터별 상세 대본(각 1,200~1,500자) + B-roll 검색 키워드 분할 생성
    → 총 10~12분 분량(6,000~7,500자), 15~20개 씬 자동 완성
    """
    client = genai.Client(api_key=api_key)
    model_name = "gemini-2.5-flash"

    # 1단계: 목차 생성
    outline_prompt = f"""
당신은 10~12분 분량의 고품격 경제·사회 다큐멘터리 수석 작가입니다.
인사말이나 채널명 자기소개는 절대 넣지 마세요.

주제: {topic.get('title', '')}
카테고리: {topic.get('category', '')}
오프닝 훅: {topic.get('hook', '')}

이 주제로 시청 지속 시간을 끝까지 잡는 **5개 챕터 목차**를 JSON으로 설계하세요.
반드시 아래 형식만 출력하세요:
{{
  "title": "최종 영상 제목",
  "chapters": [
    {{
      "chapter_num": 1,
      "chapter_title": "챕터 소제목 (짧고 강렬하게)",
      "core_message": "이 챕터에서 다룰 핵심 내용과 통계/사례"
    }}
  ]
}}
"""
    outline_resp = client.models.generate_content(
        model=model_name,
        contents=outline_prompt,
        config=types.GenerateContentConfig(temperature=0.7),
    )
    outline = _extract_json(outline_resp.text)

    # 2단계: 챕터별 상세 대본 + B-roll 키워드 생성
    all_scenes = []
    scene_counter = 1

    for ch in outline.get("chapters", []):
        ch_num = ch.get("chapter_num", 1)
        ch_title = ch.get("chapter_title", "")
        core_msg = ch.get("core_message", "")

        ch_prompt = f"""
당신은 경제 다큐멘터리 메인 작가입니다.
전체 제목: {outline.get('title', '')}
현재 챕터 {ch_num}: {ch_title}
핵심 내용: {core_msg}

이 챕터를 **약 2분~2분 30초 분량(총 1,200자 이상)**으로 깊이 있게 작성하되,
시청자가 지루하지 않도록 **4개의 씬(Scene)**으로 쪼개서 작성하세요.
- 각 씬의 narration은 **300~380자**의 자연스러운 구어체 다큐멘터리 톤으로 작성하세요.
- 인사말이나 특정 채널명 언급 금지. 첫 문장부터 팩트·질문·수치로 몰입감을 주세요.
- visual_type은 "broll"(실사 동영상)과 "editorial"(이코노미스트풍 일러스트)을 번갈아 지정하세요.
- broll_query는 Pexels 무료 동영상 검색에 바로 쓸 수 있는 **구체적인 영어 키워드 2~3단어**로 적으세요. (예: "Seoul night city", "stock market graph", "empty office building")
- visual_prompt는 일러스트/이미지 생성용 영어 묘사를 적으세요.

반드시 아래 JSON 배열 형식만 출력하세요:
[
  {{
    "narration": "자연스러운 TTS용 나레이션 텍스트...",
    "visual_type": "broll",
    "broll_query": "Seoul night traffic",
    "visual_prompt": "Minimalist editorial illustration of...",
    "highlight_words": ["10조 원", "35%"]
  }}
]
"""
        ch_resp = client.models.generate_content(
            model=model_name,
            contents=ch_prompt,
            config=types.GenerateContentConfig(temperature=0.7),
        )
        ch_scenes = _extract_json(ch_resp.text)

        for sc in ch_scenes:
            sc["scene_num"] = scene_counter
            sc["chapter_num"] = ch_num
            sc["chapter_title"] = ch_title
            all_scenes.append(sc)
            scene_counter += 1

    return {
        "title": outline.get("title", topic.get("title", "")),
        "scenes": all_scenes,
    }
