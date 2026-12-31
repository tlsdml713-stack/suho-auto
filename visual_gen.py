import io
import os
import textwrap
import requests
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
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


def generate_ai_image(api_key: str, prompt: str, style: str = "editorial") -> bytes:
    """
    style='editorial': 이코노미스트풍 에디토리얼 일러스트
    style='photo': 35mm 다큐멘터리 실사 사진
    """
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )

    if style == "photo":
        styled_prompt = (
            f"Generate a 16:9 widescreen candid documentary photograph, shot on 35mm lens, "
            f"natural lighting, realistic skin texture, slight film grain, muted editorial color grading, "
            f"modern Seoul South Korea atmosphere, no neon glow, no CGI look, no text overlay. "
            f"Subject: {prompt}"
        )
    else:
        styled_prompt = (
            f"Generate a 16:9 widescreen minimalist editorial illustration in the style of The Economist magazine, "
            f"matte paper texture, muted navy and warm beige color palette, clean flat shapes, "
            f"subtle shading, sophisticated conceptual art, no glossy 3D render, no neon, no text overlay. "
            f"Subject: {prompt}"
        )

    last_error = None
    for model_name in ["gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"]:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=styled_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                ),
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    return part.inline_data.data
        except Exception as e:
            last_error = e
            continue

    raise RuntimeError(f"이미지 생성 실패: {last_error}")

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

    margin = 100
    draw.rounded_rectangle(
        [margin, margin, w - margin, h - margin],
        radius=36,
        fill=(24, 32, 48),
        outline=(55, 70, 95),
        width=4,
    )

    draw.rounded_rectangle(
        [margin + 70, margin + 70, margin + 350, margin + 132],
        radius=16,
        fill=accent_color,
    )
    font_badge = get_korean_font(32)
    draw.text((margin + 100, margin + 82), badge, font=font_badge, fill=(15, 20, 30))

    font_title = get_korean_font(72)
    wrapped_title = textwrap.wrap(title, width=18)
    y_cursor = margin + 195
    for line in wrapped_title[:2]:
        draw.text((margin + 70, y_cursor), line, font=font_title, fill=(245, 247, 250))
        y_cursor += 98

    font_val = get_korean_font(138)
    draw.text((margin + 70, y_cursor + 50), highlight_value, font=font_val, fill=accent_color)

    if subtitle:
        font_sub = get_korean_font(46)
        wrapped_sub = textwrap.wrap(subtitle, width=28)
        sub_y = h - margin - 195
        for line in wrapped_sub[:2]:
            draw.text((margin + 70, sub_y), line, font=font_sub, fill=(185, 198, 218))
            sub_y += 66

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def create_thumbnail_draft(
    main_text: str,
    sub_text: str,
    tag_text: str = "필수 확인",
    style_idx: int = 0,
    bg_image_bytes: bytes = None,
) -> bytes:
    """AI 일러스트 배경 + 어두운 그라데이션 + 외곽선 텍스트를 합성한 유튜브 썸네일 (1280x720)."""
    w, h = 1280, 720
    themes = [
        {"bg": (14, 18, 26), "main": (255, 224, 51), "sub": (255, 255, 255), "tag_bg": (230, 57, 70)},
        {"bg": (10, 25, 47), "main": (100, 255, 218), "sub": (245, 248, 252), "tag_bg": (255, 166, 0)},
        {"bg": (28, 15, 20), "main": (255, 255, 255), "sub": (255, 209, 102), "tag_bg": (255, 59, 92)},
    ]
    t = themes[style_idx % len(themes)]

    # 1. 배경 이미지 준비 (AI 일러스트가 있으면 합성, 없으면 다크 배경)
    if bg_image_bytes:
        bg = Image.open(io.BytesIO(bg_image_bytes)).convert("RGB")
        bg = bg.resize((w, h), Image.LANCZOS)
        # 배경을 살짝 어둡고 선명하게 보정
        bg = ImageEnhance.Brightness(bg).enhance(0.65)
        bg = ImageEnhance.Contrast(bg).enhance(1.15)
        img = bg.convert("RGBA")

        # 텍스트 가독성을 위한 좌→우 어두운 그라데이션 오버레이
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        for x in range(w):
            # 왼쪽(텍스트 영역)은 진하게(alpha 215), 오른쪽은 이미지가 보이게(alpha 60)
            alpha = int(215 - (x / w) * 155)
            odraw.line([(x, 0), (x, h)], fill=(10, 14, 22, alpha))
        img = Image.alpha_composite(img, overlay).convert("RGB")
    else:
        img = Image.new("RGB", (w, h), t["bg"])

    draw = ImageDraw.Draw(img)

    # 2. 테두리 포인트 바
    draw.rectangle([0, 0, 22, h], fill=t["tag_bg"])
    draw.rectangle([0, h - 14, w, h], fill=t["main"])

    # 3. 상단 태그 배지
    font_tag = get_korean_font(40)
    tag_bbox = draw.textbbox((0, 0), tag_text, font=font_tag)
    tag_w = tag_bbox[2] - tag_bbox[0] + 64
    draw.rounded_rectangle([75, 70, 75 + tag_w, 142], radius=14, fill=t["tag_bg"])
    draw.text((107, 82), tag_text, font=font_tag, fill=(255, 255, 255))

    # 4. 서브 문구 (외곽선 적용)
    font_sub = get_korean_font(58)
    draw.text(
        (75, 185),
        sub_text,
        font=font_sub,
        fill=t["sub"],
        stroke_width=4,
        stroke_fill=(0, 0, 0),
    )

    # 5. 메인 후킹 문구 (문장 잘림 방지: 길이에 따라 폰트 크기 & 줄바꿈 자동 조절)
    text_len = len(main_text.strip())
    if text_len <= 12:
        font_size, wrap_w, line_gap, start_y = 118, 9, 145, 290
    elif text_len <= 20:
        font_size, wrap_w, line_gap, start_y = 94, 11, 118, 275
    else:
        font_size, wrap_w, line_gap, start_y = 76, 13, 98, 260

    font_main = get_korean_font(font_size)
    wrapped = textwrap.wrap(main_text, width=wrap_w)
    y = start_y
    for line in wrapped[:3]:  # 최대 3줄까지 모두 출력 (잘림 방지)
        draw.text((83, y + 7), line, font=font_main, fill=(0, 0, 0))
        draw.text(
            (75, y),
            line,
            font=font_main,
            fill=t["main"],
            stroke_width=6,
            stroke_fill=(0, 0, 0),
        )
        y += line_gap

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
