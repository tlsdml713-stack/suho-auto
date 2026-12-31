import io
import json
import zipfile


def build_asset_zip(
    script_data=None,
    sample_audio: bytes = None,
    ai_image: bytes = None,
    infographic_card: bytes = None,
    thumbnails: list = None,
) -> bytes:
    """생성된 모든 에셋(대본, 음성, 일러스트, 카드, 썸네일 3안)을 하나의 ZIP으로 묶습니다."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 1. 대본 & 메타데이터
        if script_data is not None:
            zf.writestr(
                "01_script/script.json",
                json.dumps(script_data, ensure_ascii=False, indent=2),
            )
            # 바로 읽기 좋은 텍스트 버전
            if isinstance(script_data, dict):
                lines = []
                for k, v in script_data.items():
                    lines.append(f"[{k}]\n{v}\n")
                zf.writestr("01_script/script.txt", "\n".join(lines))
            else:
                zf.writestr("01_script/script.txt", str(script_data))

        # 2. 음성 (MP3)
        if sample_audio:
            zf.writestr("02_audio/narration_sample.mp3", sample_audio)

        # 3. AI 일러스트 & 인포그래픽 카드
        if ai_image:
            zf.writestr("03_visuals/ai_illustration.png", ai_image)
        if infographic_card:
            zf.writestr("03_visuals/infographic_card.png", infographic_card)

        # 4. 썸네일 3안
        if thumbnails:
            for idx, tb in enumerate(thumbnails, start=1):
                if tb:
                    zf.writestr(f"04_thumbnails/thumbnail_{idx}.png", tb)

    buf.seek(0)
    return buf.getvalue()
