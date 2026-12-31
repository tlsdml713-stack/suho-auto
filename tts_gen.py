import requests

# ElevenLabs 다큐/스토리텔링에 잘 어울리는 기본 다국어 지원 보이스 후보
VOICE_PRESETS = {
    "커스텀 청년 보이스 (수호천사 스타일)": "zBfkllpYmUyxwRyQt8Zw",
    "Brian (차분·묵직한 남성 다큐 톤)": "nPczCjzI2devNBz1zQrb",
    "Adam (젊고 묵직한 유튜브 중저음)": "pNInz6obpgDQGcFmaJgB",
    "Chris (젊고 차분·편안한 남성 톤)": "iP95p4xoKVk53GoZ742B",
    "Eric (신뢰감 있는 젊은 해설 톤)": "cjVigY5qzO86Huf0OWal",
    "Daniel (신뢰감 있는 남성 해설 톤)": "onwK4e9ZLuTAKqWW03F9",
    "Sarah (차분하고 또렷한 여성 톤)": "EXAVITQu4vr4xnSDxMaL",
    "Liam (자연스러운 젊은 남성 톤)": "TX3LPaxmHKxFdv7VOQHJ",
}

def generate_tts_audio(
    api_key: str,
    text: str,
    voice_id: str,
    stability: float = 0.45,
    similarity_boost: float = 0.75,
    style: float = 0.25,
    speed: float = 1.08,
) -> bytes:
    """ElevenLabs API로 자연스러운 숨소리·억양·속도가 조절된 한국어 MP3 바이트를 생성합니다."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
            "style": style,
            "use_speaker_boost": True,
            "speed": speed,
        },
    }
    response = requests.post(url, json=payload, headers=headers, timeout=60)
    if response.status_code != 200:
        raise RuntimeError(f"ElevenLabs 오류 ({response.status_code}): {response.text}")
    return response.content
