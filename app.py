import json
import streamlit as st
from radar import get_daily_topics
from script_gen import generate_full_script
from tts_gen import VOICE_PRESETS, generate_tts_audio
from visual_gen import generate_ai_image, create_infographic_card, create_thumbnail_draft

st.set_page_config(page_title="수호천사형 AI 롱폼 자동화", layout="wide")
st.title("🎬 수호천사형 AI 롱폼 자동화 스튜디오")
st.caption("어디서든 접속 가능한 나만의 경제 롱폼 제작 웹앱")

gemini_key = st.secrets.get("GEMINI_API_KEY", "")
eleven_key = st.secrets.get("ELEVENLABS_API_KEY", "")

for k, v in [
    ("topics", []),
    ("selected_topic", None),
    ("script_data", None),
    ("sample_audio", None),
]:
    if k not in st.session_state:
        st.session_state[k] = v

if not gemini_key:
    st.warning("설정의 Secrets에 `GEMINI_API_KEY`를 먼저 등록해 주세요.")
    st.stop()

# 1단계: 오늘의 추천 주제 3선
st.subheader("1단계: 오늘의 추천 주제 3선")
if st.button("📡 오늘 영상 만들어줘 (추천 주제 3선 뽑기)", type="primary"):
    with st.spinner("오늘 잘 터질 주제를 분석 중입니다..."):
        st.session_state.topics = get_daily_topics(gemini_key)
        st.session_state.selected_topic = None
        st.session_state.script_data = None
        st.session_state.sample_audio = None

if st.session_state.topics:
    cols = st.columns(3)
    for idx, topic in enumerate(st.session_state.topics):
        with cols[idx]:
            st.markdown(f"### [{topic.get('category', '')}]")
            st.markdown(f"**{topic.get('title', '')}**")
            st.info(f"🎣 훅: {topic.get('hook', '')}")
            st.write(f"**추천 이유:** {topic.get('reason', '')}")
            st.caption(f"핵심 관점: {topic.get('angle', '')}")
            if st.button(f"이 주제로 대본 만들기 ({idx+1}번)", key=f"sel_{idx}"):
                st.session_state.selected_topic = topic
                st.session_state.script_data = None
                st.session_state.sample_audio = None

# 2단계: 대본 + 컷 타입 + 자막 위치 자동 설계
if st.session_state.selected_topic:
    st.divider()
    st.subheader("2단계: 대본 & 시각·자막 설계도 생성")
    st.success(f"✅ 선택된 주제: **{st.session_state.selected_topic['title']}**")

    if st.button("✍️ 풀 오토 대본 & 컷 설계도 생성하기", type="primary"):
        with st.spinner("구어체 호흡 대본과 컷별 자막 위치를 설계 중입니다... (약 20~40초 소요)"):
            st.session_state.script_data = generate_full_script(gemini_key, st.session_state.selected_topic)
            st.session_state.sample_audio = None

# 3단계: 고품질 TTS (ElevenLabs) 미리듣기 & 테스트
if st.session_state.script_data:
    data = st.session_state.script_data
    st.markdown(f"#### 🎬 최종 추천 제목: **{data.get('video_title', '')}**")
    st.write(f"**예상 분량:** 약 {data.get('estimated_minutes', 12)}분 | **총 씬(컷) 수:** {len(data.get('scenes', []))}개")
    st.write(f"**썸네일 문구 후보 3안:** `{'` · `'.join(data.get('thumbnail_texts', []))}`")

    st.divider()
    st.subheader("3단계: 고품질 보이스(ElevenLabs) 테스트 & 미리듣기")
    if not eleven_key:
        st.warning("설정의 Secrets에 `ELEVENLABS_API_KEY`가 등록되지 않았습니다.")
    else:
        col_v1, col_v2, col_v3 = st.columns([2, 1, 1])
        with col_v1:
            voice_name = st.selectbox("성우 톤 선택", list(VOICE_PRESETS.keys()))
        with col_v2:
            stability = st.slider("감정·억양 폭 (낮을수록 풍부)", 0.25, 0.85, 0.45, 0.05)
        with col_v3:
            speed = st.slider("말하기 속도 (1.05~1.12 추천)", 0.85, 1.20, 1.08, 0.01)

        first_scene = data.get("scenes", [{}])[0]
        test_text = st.text_area(
            "테스트할 대사 (기본: Scene 1 도입부 훅)",
            value=first_scene.get("narration", ""),
            height=110,
        )
        if st.button("🎙️ 고품질 음성 생성해서 들어보기", type="primary"):
            with st.spinner("ElevenLabs에서 숨소리·억양을 살려 음성을 생성 중입니다..."):
                st.session_state.sample_audio = generate_tts_audio(
                    api_key=eleven_key,
                    text=test_text,
                    voice_id=VOICE_PRESETS[voice_name],
                    stability=stability,
                    speed=speed,
                )

        if st.session_state.sample_audio:
            st.audio(st.session_state.sample_audio, format="audio/mp3")
            st.download_button(
                label="📥 테스트 음성 MP3 다운로드",
                data=st.session_state.sample_audio,
                file_name="scene1_voice.mp3",
                mime="audio/mpeg",
            )

    st.divider()
    json_str = json.dumps(data, ensure_ascii=False, indent=2)
    st.download_button(
        label="📥 설계도 JSON 파일 다운로드",
        data=json_str,
        file_name="script_plan.json",
        mime="application/json",
    )

    with st.expander("📋 장면별 대본 · 화면 타입 · 자막 위치 미리보기", expanded=False):
        for scene in data.get("scenes", []):
            vtype = scene.get("visual_type", "image")
            layout = scene.get("subtitle_layout", "bottom")
            badge = "🎥 AI영상" if vtype == "video" else ("📊 인포카드" if vtype == "card" else "🖼️ AI이미지")
            st.markdown(f"**Scene {scene.get('scene_id')}** `[{badge}]` `[자막위치: {layout}]` — *{scene.get('chapter', '')}*")
            st.write(scene.get("narration", ""))
            kws = ", ".join(scene.get("highlight_keywords", []))
            st.caption(f"강조 키워드: {kws} | 이미지 프롬프트: {scene.get('visual_prompt', '')}")
            st.markdown("---")
