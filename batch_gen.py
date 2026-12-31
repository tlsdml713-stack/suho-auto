import json
from tts_gen import generate_tts_audio
from visual_gen import generate_ai_image, create_infographic_card


def extract_scenes(script_data) -> list:
    """script_data 구조가 조금씩 달라도 씬(장면) 리스트를 안전하게 추출합니다."""
    if isinstance(script_data, str):
        try:
            script_data = json.loads(script_data)
        except Exception:
            return [{"narration": script_data, "visual_prompt": script_data[:120]}]

    if isinstance(script_data, list):
        return script_data

    if isinstance(script_data, dict):
        for key in ("scenes", "scene_list", "segments", "sections", "cuts"):
            val = script_data.get(key)
            if isinstance(val, list) and val:
                return val
        # 키가 없으면 단일 씬으로 처리
        return [script_data]

    return []


def run_batch_generation(
    script_data,
    gemini_key: str,
    eleven_key: str,
    voice_id: str,
    max_ai_images: int = 4,
    progress_callback=None,
) -> list:
    """
    모든 씬에 대해 음성(MP3)과 이미지(AI 일러스트 또는 인포그래픽 카드)를 일괄 생성합니다.
    - max_ai_images: 비용/속도 절약을 위해 앞쪽 N개 핵심 씬만 AI 일러스트로 생성하고,
      나머지는 비용 0원인 인포그래픽 카드로 자동 채웁니다.
    """
    scenes = extract_scenes(script_data)
    results = []
    total = len(scenes)

    for idx, scene in enumerate(scenes):
        scene_num = idx + 1
        if isinstance(scene, str):
            narration = scene
            title = f"장면 {scene_num}"
            visual_prompt = scene[:150]
        else:
            narration = (
                scene.get("narration")
                or scene.get("script")
                or scene.get("text")
                or scene.get("voiceover")
                or ""
            )
            title = scene.get("title") or scene.get("heading") or f"장면 {scene_num}"
            visual_prompt = (
                scene.get("image_prompt")
                or scene.get("visual_prompt")
                or scene.get("prompt")
                or scene.get("visual")
                or title
            )
            highlight = scene.get("highlight") or scene.get("key_stat") or ""
            subtitle = scene.get("subtitle") or (narration[:45] + "..." if len(narration) > 45 else narration)

        if progress_callback:
            progress_callback(idx, total, f"씬 {scene_num}/{total} 생성 중: {title[:20]}")

        # 1. 씬별 음성 생성 (ElevenLabs)
        audio_bytes = None
        if eleven_key and narration.strip():
            try:
                audio_bytes = generate_tts_audio(eleven_key, narration.strip(), voice_id)
            except Exception as e:
                print(f"[씬 {scene_num}] 음성 생성 실패: {e}")

        # 2. 씬별 시각 자료 생성 (일러스트 ↔ 실사 자동 교차, 나머지 씬은 인포그래픽 카드)
        img_bytes = None
        img_type = "card"
        if gemini_key and idx < max_ai_images:
            # 0, 2, 4... 는 일러스트(editorial), 1, 3, 5... 는 실사(photo)
            chosen_style = "editorial" if idx % 2 == 0 else "photo"
            try:
                img_bytes = generate_ai_image(gemini_key, str(visual_prompt), style=chosen_style)
                img_type = chosen_style  # 파일명에도 scene_01_editorial.png, scene_02_photo.png 로 구분!
            except Exception as e:
                print(f"[씬 {scene_num}] AI 이미지 실패 → 인포그래픽 카드로 대체: {e}")

        if img_bytes is None:
            img_bytes = create_infographic_card(
                title=str(title),
                highlight_value=str(highlight) if isinstance(scene, dict) and scene.get("highlight") else f"POINT {scene_num:02d}",
                subtitle=str(subtitle) if isinstance(scene, dict) else narration[:45],
                badge=f"SCENE {scene_num:02d}",
            )

        results.append({
            "index": scene_num,
            "title": str(title),
            "narration": narration,
            "audio": audio_bytes,
            "image": img_bytes,
            "image_type": img_type,
        })

    if progress_callback:
        progress_callback(total, total, "전체 씬 일괄 생성 완료!")

    return results
