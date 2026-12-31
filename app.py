import json
import streamlit as st
from radar import get_daily_topics
from script_gen import generate_full_script
from tts_gen import VOICE_PRESETS, generate_tts_audio
from visual_gen import (
    generate_ai_image,
    create_infographic_card,
    create_thumbnail_draft,
)
from batch_gen import run_batch_generation
from packager import build_asset_zip

st.set_page_config(page_title="수호천사형 AI 롱폼 자동화", layout="wide")
st.title("🎬 수호천사형 AI 롱폼 자동화 스튜디오")
st.caption("어디서든 접속 가능한 나만의 경제 롱폼 제작 웹앱")

gemini_key = st.secrets.get("GEMINI_API_KEY", "")
eleven_key = st.secrets.get("ELEVENLABS_API_KEY", "")

# 세션 상태 초기화
for k, v in [
    ("topics", []),
    ("selected_topic", None),
    ("script_data", None),
    ("sample_audio", None),
    ("last_ai_img", None),
    ("last_card", None),
    ("last_thumbs", []),
    ("batch_scenes", []),
]:
    if k not in st.session_state:
        st.session_state[k] = v

if not gemini_key:
    st.warning("설정의 Secrets에 `GEMINI_API_KEY`를 먼저 등록해 주세요.")
    st.stop()

# ==========================================
# 1단계: 오늘의 추천 주제 3선
# ==========================================
st.subheader("1단계: 오늘의 추천 주제 3선")
if st.button("🔎 오늘 영상 만들어줘 (추천 주제 3선 뽑기)", type="primary"):
    with st.spinner("오늘 잘 터질 주제를 분석 중입니다..."):
        st.session_state.topics = get_daily_topics(gemini_key)
        st.session_state.selected_topic = None
        st.session_state.script_data = None
        st.session_state.batch_scenes = []

if st.session_state.topics:
    for idx, t in enumerate(st.session_state.topics):
        title = t.get("title", f"주제 {idx + 1}") if isinstance(t, dict) else str(t)
        reason = t.get("reason", "") if isinstance(t, dict) else ""
        with st.container(border=True):
            c1, c2 = st.columns([4, 1])
            with c1:
                st.markdown(f"**{idx + 1}. {title}**")
                if reason:
                    st.caption(reason)
            with c2:
                if st.button("이 주제로 선택", key=f"select_topic_{idx}"):
                    st.session_state.selected_topic = t
                    st.session_state.script_data = None
                    st.session_state.batch_scenes = []
                    st.rerun()

# 선택된 주제 제목 추출 (2~4단계 자동 연동용)
sel_topic = st.session_state.get("selected_topic")
topic_title = ""
if isinstance(sel_topic, dict):
    topic_title = sel_topic.get("title", "") or sel_topic.get("topic", "")
elif isinstance(sel_topic, str):
    topic_title = sel_topic

if topic_title:
    st.success(f"✅ 현재 선택된 주제: **{topic_title}**")

# ==========================================
# 2단계: 대본 & 제작 설계도 자동 생성
# ==========================================
st.divider()
st.subheader("2단계: 대본 & 제작 설계도 자동 생성")

if st.button("📝 선택한 주제로 대본 생성하기", disabled=not bool(sel_topic)):
    with st.spinner("다큐멘터리 스타일 롱폼 대본을 작성 중입니다..."):
        st.session_state.script_data = generate_full_script(gemini_key, sel_topic)
        st.session_state.batch_scenes = []

if st.session_state.script_data:
    with st.expander("📄 생성된 대본 미리보기 (클릭해서 펼치기)", expanded=True):
        if isinstance(st.session_state.script_data, dict):
            st.json(st.session_state.script_data)
        else:
            st.write(st.session_state.script_data)

# ==========================================
# 3단계: ElevenLabs 보이스 나레이션 테스트
# ==========================================
st.divider()
st.subheader("3단계: 나레이션 음성 (ElevenLabs TTS)")

voice_names = list(VOICE_PRESETS.keys())
selected_voice_name = st.selectbox("보이스 선택", voice_names)
sample_text = st.text_area(
    "테스트할 나레이션 문장",
    value=f"안녕하세요. 오늘은 {topic_title}에 대해 핵심만 짚어드리겠습니다."
    if topic_title
    else "안녕하세요. 오늘의 핵심 경제 이슈를 알기 쉽게 정리해 드립니다.",
    height=100,
)

if st.button("🎙️ 샘플 음성 생성하기"):
    if not eleven_key:
        st.warning("설정의 Secrets에 `ELEVENLABS_API_KEY`를 먼저 등록해 주세요.")
    else:
        with st.spinner("음성을 생성 중입니다..."):
            try:
                voice_id = VOICE_PRESETS[selected_voice_name]
                audio_bytes = generate_tts_audio(eleven_key, sample_text, voice_id)
                st.session_state.sample_audio = audio_bytes
            except Exception as e:
                st.error(f"음성 생성 오류: {e}")

if st.session_state.sample_audio:
    st.audio(st.session_state.sample_audio, format="audio/mp3")
    st.download_button(
        "⬇️ 샘플 MP3 다운로드",
        data=st.session_state.sample_audio,
        file_name="narration_sample.mp3",
        mime="audio/mp3",
    )

# ==========================================
# 4단계: 시각 자료 (AI 일러스트 · 인포그래픽 카드 · 썸네일 3안)
# ==========================================
st.divider()
st.subheader("🎨 4단계: 시각 자료 & 썸네일 3안 자동 생성")

tab_img, tab_card, tab_thumb = st.tabs([
    "🖼️ AI 일러스트 생성",
    "📊 인포그래픽 카드",
    "🔥 썸네일 3안",
])

with tab_img:
    img_prompt = st.text_input(
        "이미지 프롬프트 (영문 또는 한글)",
        value=f"A minimalist editorial scene representing: {topic_title}" if topic_title else "",
        placeholder="예: a minimalist balance scale weighing documents and golden coins",
    )
    if st.button("✨ AI 일러스트 생성하기", key="btn_ai_img"):
        if not img_prompt.strip():
            st.warning("이미지 프롬프트를 입력해 주세요.")
        else:
            with st.spinner("이코노미스트풍 에디토리얼 일러스트를 생성 중입니다..."):
                try:
                    img_bytes = generate_ai_image(gemini_key, img_prompt)
                    st.session_state.last_ai_img = img_bytes
                    st.image(
                        img_bytes,
                        caption="생성된 16:9 AI 일러스트 (썸네일 배경 자동 연동!)",
                        use_container_width=True,
                    )
                    st.download_button(
                        "⬇️ 일러스트 PNG 다운로드",
                        data=img_bytes,
                        file_name="scene_illustration.png",
                        mime="image/png",
                    )
                except Exception as e:
                    st.error(f"이미지 생성 오류: {e}")

with tab_card:
    c1, c2 = st.columns(2)
    with c1:
        card_badge = st.text_input("배지 문구", value="핵심 요약")
        card_title = st.text_input(
            "카드 제목",
            value=topic_title,
            placeholder="예: 이번 영상 핵심 포인트",
        )
    with c2:
        card_val = st.text_input(
            "강조 수치/문구",
            value="",
            placeholder="예: 최대 30% 절감",
        )
        card_sub = st.text_input(
            "보조 설명",
            value="",
            placeholder="예: 관련 지표 기준 요약",
        )

    if st.button("📊 인포그래픽 카드 생성하기", key="btn_card"):
        card_bytes = create_infographic_card(
            title=card_title,
            highlight_value=card_val,
            subtitle=card_sub,
            badge=card_badge,
        )
        st.session_state.last_card = card_bytes
        st.image(card_bytes, caption="1920x1080 인포그래픽 카드", use_container_width=True)
        st.download_button(
            "⬇️ 카드 PNG 다운로드",
            data=card_bytes,
            file_name="infographic_card.png",
            mime="image/png",
        )

with tab_thumb:
    t_tag = st.text_input("썸네일 태그", value="필수 확인")
    t_sub = st.text_input(
        "서브 문구",
        value="",
        placeholder="예: 지금 모르면 손해 보는 이유",
    )
    t_main = st.text_input(
        "메인 후킹 문구",
        value=topic_title if topic_title else "",
        placeholder="예: 핵심 한눈에 정리",
    )
    use_bg = st.checkbox("방금 생성한 AI 일러스트를 배경으로 합성하기", value=True)

    if st.button("🔥 썸네일 3안 한 번에 만들기", key="btn_thumb"):
        bg_bytes = st.session_state.get("last_ai_img") if use_bg else None
        if use_bg and not bg_bytes:
            st.info(
                "아직 생성된 AI 일러스트가 없어 기본 다크 배경으로 생성합니다. "
                "먼저 'AI 일러스트 생성' 탭에서 이미지를 뽑아보세요!"
            )

        thumbs = []
        cols = st.columns(3)
        for idx, col in enumerate(cols):
            with col:
                tb = create_thumbnail_draft(
                    t_main, t_sub, t_tag, style_idx=idx, bg_image_bytes=bg_bytes
                )
                thumbs.append(tb)
                st.image(tb, caption=f"썸네일 {idx + 1}안", use_container_width=True)
                st.download_button(
                    f"⬇️ {idx + 1}안 다운로드",
                    data=tb,
                    file_name=f"thumbnail_{idx + 1}.png",
                    mime="image/png",
                    key=f"dl_thumb_{idx}",
                )
        st.session_state.last_thumbs = thumbs

# ==========================================
# 4.5단계: 원클릭 씬(Scene)별 일괄 생성 모드
# ==========================================
st.divider()
st.subheader("⚡ 원클릭 전체 씬(Scene) 일괄 생성")
st.caption("2단계 대본의 모든 장면을 자동으로 돌면서 씬별 음성(MP3)과 일러스트/카드를 한 번에 만듭니다.")

b_col1, b_col2 = st.columns([2, 1])
with b_col1:
    max_ai = st.slider(
        "AI 일러스트로 생성할 핵심 씬 개수 (나머지는 무료 인포그래픽 카드로 자동 채움)",
        min_value=0,
        max_value=10,
        value=3,
    )
with b_col2:
    run_batch = st.button(
        "🚀 전체 씬 일괄 생성 시작",
        type="primary",
        disabled=not bool(st.session_state.get("script_data")),
        use_container_width=True,
    )

if run_batch:
    if not eleven_key:
        st.warning("설정의 Secrets에 `ELEVENLABS_API_KEY`를 먼저 등록해 주세요.")
    else:
        prog_bar = st.progress(0.0, text="일괄 생성 준비 중...")

        def _update(done, total, msg):
            prog_bar.progress(done / max(total, 1), text=msg)

        voice_id = VOICE_PRESETS[selected_voice_name]
        st.session_state.batch_scenes = run_batch_generation(
            script_data=st.session_state.script_data,
            gemini_key=gemini_key,
            eleven_key=eleven_key,
            voice_id=voice_id,
            max_ai_images=max_ai,
            progress_callback=_update,
        )
        st.success(
            f"총 {len(st.session_state.batch_scenes)}개 씬 생성 완료! "
            "아래 5단계에서 ZIP으로 바로 내려받으세요."
        )

if st.session_state.get("batch_scenes"):
    with st.expander(
        f"👀 생성된 씬 미리보기 ({len(st.session_state.batch_scenes)}개)",
        expanded=False,
    ):
        for sc in st.session_state.batch_scenes:
            c1, c2 = st.columns([1, 2])
            with c1:
                st.image(
                    sc["image"],
                    caption=f"Scene {sc['index']:02d} ({sc['image_type']})",
                    use_container_width=True,
                )
            with c2:
                st.markdown(f"**{sc['index']:02d}. {sc['title']}**")
                st.caption(sc["narration"])
                if sc.get("audio"):
                    st.audio(sc["audio"], format="audio/mp3")

# ==========================================
# 5단계: 최종 에셋 ZIP 일괄 다운로드
# ==========================================
st.divider()
st.subheader("📦 5단계: 전체 에셋 ZIP 일괄 다운로드")

ready_items = {
    "대본 데이터": st.session_state.get("script_data") is not None,
    "나레이션 음성 (MP3)": st.session_state.get("sample_audio") is not None,
    "AI 일러스트 (PNG)": st.session_state.get("last_ai_img") is not None,
    "인포그래픽 카드 (PNG)": st.session_state.get("last_card") is not None,
    "썸네일 3안 (PNG)": bool(st.session_state.get("last_thumbs")),
    "씬별 일괄 에셋": bool(st.session_state.get("batch_scenes")),
}

cols = st.columns(6)
for (name, ok), col in zip(ready_items.items(), cols):
    col.metric(label=name, value="준비됨" if ok else "대기")

if any(ready_items.values()):
    zip_bytes = build_asset_zip(
        script_data=st.session_state.get("script_data"),
        sample_audio=st.session_state.get("sample_audio"),
        ai_image=st.session_state.get("last_ai_img"),
        infographic_card=st.session_state.get("last_card"),
        thumbnails=st.session_state.get("last_thumbs"),
        batch_scenes=st.session_state.get("batch_scenes"),
    )
    st.download_button(
        label="⬇️ 준비된 에셋 한 번에 ZIP 다운로드",
        data=zip_bytes,
        file_name="suho_longform_assets.zip",
        mime="application/zip",
        type="primary",
    )
else:
    st.info(
        "위 2~4단계에서 대본·음성·이미지 등을 하나 이상 생성하면 "
        "이곳에서 한 번에 ZIP으로 내려받을 수 있습니다."
    )
