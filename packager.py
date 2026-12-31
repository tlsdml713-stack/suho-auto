import io
import json
import zipfile


def build_asset_zip(
    script_data=None,
    sample_audio: bytes = None,
    ai_image: bytes = None,
    infographic_card: bytes = None,
    thumbnails: list = None,
    batch_scenes: list = None,
) -> bytes:
    """생성된 모든 에셋(대본, 씬별 음성·이미지, 썸네일 3안)을 하나의 ZIP으로 묶습니다."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 1. 대본 & 메타데이터
        if script_data is not None:
            zf.writestr(
                "01_script/script.json",
                json.dumps(script_data, ensure_ascii=False, indent=2),
            )
            if isinstance(script_data, dict):
                lines = [f"[{k}]\n{v}\n" for k, v in script_data.items()]
                zf.writestr("01_script/script.txt", "\n".join(lines))
            else:
                zf.writestr("01_script/script.txt", str(script_data))

        # 2. 일괄 생성된 씬별 에셋 (번호순 정렬)
        if batch_scenes:
            for item in batch_scenes:
                num = item["index"]
                if item.get("audio"):
                    zf.writestr(f"02_audio/scene_{num:02d}.mp3", item["audio"])
                if item.get("image"):
                    zf.writestr(f"03_visuals/scene_{num:02d}_{item['image_type']}.png", item["image"])

        # 3. 개별 테스트 에셋 (있는 경우)
        if sample_audio:
            zf.writestr("02_audio/narration_sample.mp3", sample_audio)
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
