import io
import os
import textwrap
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types

# 한글 폰트 자동 다운로드 (안정적인 GitHub raw 주소 사용)
FONT_DIR = "/tmp/suho_fonts"
FONT_BOLD_PATH = os.path.join(FONT_DIR, "NanumGothicBold.ttf")
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Bold.ttf"


def get_korean_font(size: int) -> ImageFont.FreeTypeFont:
    """한글이 깨지지 않는 볼드 폰트를 불러옵니다 (없으면 자동 다운로드)."""
    os.makedirs(FONT_DIR, exist_ok=True)
    if not os.path.exists(FONT_BOLD_PATH) or os.path.getsize(FONT_BOLD_PATH) < 100000:
        try:
            res = requests.get(FONT_URL, timeout=15)
            if res.status_code == 200 and len(res.content) > 100000:
                with open(FONT_BOLD_PATH, "wb") as f:
                    f.write(res.content)
        except Exception:
            pass

    if os.path.exists(FONT_BOLD_PATH) and os.path.getsize(FONT_BOLD_PATH) > 100000:
        return ImageFont.truetype(FONT_BOLD_PATH, size)
    return ImageFont.load_default()


def generate_ai_image(api_key: str, prompt: str, aspect_ratio: str = "16:9") -> bytes:
    """Gemini Developer API로 경제 다큐 톤 AI 일러스트를 생성합니다."""
    client = genai.Client(api_key=api_key)
    styled_prompt = (
        f"Generate a 16:9 widescreen image. "
        f"Modern Korean economy documentary style illustration, dark sleek aesthetic, "
        f"high contrast lighting, clean composition, minimal clutter, no text overlay. "
        f"Subject: {prompt}"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=styled_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE", "TEXT"],
        ),
    )

    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            return part.inline_data.data

    raise RuntimeError("이미지 데이터가 반환되지 않았습니다. 프롬프트를 조금 더 구체적으로 입력해 보세요.")


def create_infographic_card(
    title: str,
    highlight_value: str,
    subtitle: str = "",
    badge: str = "KEY POINT",
    accent_color: tuple = (255, 204, 0),
) -> bytes:
    """1920x1080 다크 모드 인포그래픽 카드를 생성합니다."""
    w, h = 1920, 1080
    img = Image.new("RGB", (w, h), (15, 20, 30))
    draw = ImageDraw.Draw(img)

    # 은은한 그라데이션 테두리 카드
    margin = 100
    draw.rounded_rectangle(
        [margin, margin, w - margin, h - margin],
        radius=36,
        fill=(24, 32, 48),
        outline=(55, 70, 95),
        width=4,
    )

    # 상단 포인트 라인 & 배지
    draw.rounded_rectangle(
        [margin + 70, margin + 70, margin + 320, margin + 128],
        radius=16,
        fill=accent_color,
    )
    font_badge = get_korean_font(30)
    draw.text((margin + 105, margin + 81), badge, font=font_badge, fill=(15, 20, 30))

    # 제목
    font_title = get_korean_font(68)
    wrapped_title = textwrap.wrap(title, width=18)
    y_cursor = margin + 190
    for line in wrapped_title[:2]:
        draw.text((margin + 70, y_cursor), line, font=font_title, fill=(245, 247, 250))
        y_cursor += 92

    # 핵심 수치/문구 강조
    font_val = get_korean_font(128)
    draw.text((margin + 70, y_cursor + 50), highlight_value, font=font_val, fill=accent_color)

    # 보조 설명
    if subtitle:
        font_sub = get_korean_font(44)
        wrapped_sub = textwrap.wrap(subtitle, width=28)
        sub_y = h - margin - 200
        for line in wrapped_sub[:2]:
            draw.text((margin + 70, sub_y), line, font=font_sub, fill=(185, 198, 218))
            sub_y += 62

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def create_thumbnail_draft(
    main_text: str,
    sub_text: str,
    tag_text: str = "필수 확인",
    style_idx: int = 0,
) -> bytes:
    """유튜브 썸네일 3안(고대비 경제 다큐 스타일, 1280x720)을 생성합니다."""
    w, h = 1280, 720
    themes = [
        {"bg": (14, 18, 26), "main": (255, 224, 51), "sub": (255, 255, 255), "tag_bg": (230, 57, 70)},
        {"bg": (10, 25, 47), "main": (100, 255, 218), "sub": (240, 244, 248), "tag_bg": (255, 183, 3)},
        {"bg": (28, 15, 20), "main": (255, 255, 255), "sub": (255, 190, 11), "tag_bg": (255, 77, 109)},
    ]
    t = themes[style_idx % len(themes)]

    img = Image.new("RGB", (w, h), t["bg"])
    draw = ImageDraw.Draw(img)

    # 배경 포인트 바
    draw.rectangle([0, 0, 28, h], fill=t["tag_bg"])
    draw.rectangle([0, h - 18, w, h], fill=t["main"])

    # 상단 태그
    font_tag = get_korean_font(42)
    draw.rounded_rectangle([80, 75, 360, 150], radius=14, fill=t["tag_bg"])
    draw.text((115, 88), tag_text, font=font_tag, fill=(255, 255, 255))

    # 서브 문구
    font_sub = get_korean_font(62)
    draw.text((80, 190), sub_text, font=font_sub, fill=t["sub"])

    # 메인 후킹 문구 (2줄 자동 줄바꿈)
    font_main = get_korean_font(124)
    wrapped = textwrap.wrap(main_text, width=9)
    y = 300
    for line in wrapped[:2]:
        # 가독성 그림자
        draw.text((86, y + 6), line, font=font_main, fill=(0, 0, 0))
        draw.text((80, y), line, font=font_main, fill=t["main"])
        y += 148

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
