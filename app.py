import json
import streamlit as st
from radar import get_daily_topics
from script_gen import generate_full_script

st.set_page_config(page_title="수호천사형 AI 롱폼 자동화", layout="wide")
st.title("🎬 수호천사형 AI 롱폼 자동화 스튜디오")
st.caption("어디서든 접속 가능한 나만의 경제 롱폼 제작 웹앱")

api_key = st.secrets.get("GEMINI_API_KEY", "")

if "topics" not in st.session_state:
    st.session_state.topics = []
if "selected_topic" not in st.session_state:
    st.session_state.selected_topic = None
if "script_data" not in st.session_state:
    st.session_state.script_data = None

if not api_key:
    st.warning("설정의 Secrets에 `GEMINI_API_KEY`를 먼저 등록해 주세요.")
    st.stop()

# 1단계: 오늘의 추천 주제 3선
st.subheader("1단계: 오늘의 추천 주제 3선")
if st.button("📡 오늘 영상 만들어줘 (추천 주제 3선 뽑기)", type="primary"):
    with st.spinner("오늘 잘 터질 주제를 분석 중입니다..."):
        st.session_state.topics = get_daily_topics(api_key)
        st.session_state.selected_topic = None
        st.session_state.script_data = None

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

# 2단계: 대본 + 컷 타입 + 자막 위치 자동 설계
if st.session_state.selected_topic:
    st.divider()
    st.subheader("2단계: 대본 & 시각·자막 설계도 생성")
    st.success(f"✅ 선택된 주제: **{st.session_state.selected_topic['title']}**")

    if st.button("✍️ 풀 오토 대본 & 컷 설계도 생성하기", type="primary"):
        with st.spinner("구어체 호흡 대본과 컷별 자막 위치를 설계 중입니다... (약 20~40초 소요)"):
            st.session_state.script_data = generate_full_script(api_key, st.session_state.selected_topic)

if st.session_state.script_data:
    data = st.session_state.script_data
    st.markdown(f"#### 🎬 최종 추천 제목: **{data.get('video_title', '')}**")
    st.write(f"**예상 분량:** 약 {data.get('estimated_minutes', 12)}분 | **총 씬(컷) 수:** {len(data.get('scenes', []))}개")
    st.write(f"**썸네일 문구 후보 3안:** `{'` · `'.join(data.get('thumbnail_texts', []))}`")

    # 다음 단계(TTS/영상 합성)에 그대로 넘길 수 있는 JSON 다운로드 버튼
    json_str = json.dumps(data, ensure_ascii=False, indent=2)
    st.download_button(
        label="📥 설계도 JSON 파일 다운로드",
        data=json_str,
        file_name="script_plan.json",
        mime="application/json",
    )

    with st.expander("📋 장면별 대본 · 화면 타입 · 자막 위치 미리보기", expanded=True):
        for scene in data.get("scenes", []):
            vtype = scene.get("visual_type", "image")
            layout = scene.get("subtitle_layout", "bottom")
            badge = "🎥 AI영상" if vtype == "video" else ("📊 인포카드" if vtype == "card" else "🖼️ AI이미지")
            st.markdown(f"**Scene {scene.get('scene_id')}** `[{badge}]` `[자막위치: {layout}]` — *{scene.get('chapter', '')}*")
            st.write(scene.get("narration", ""))
            kws = ", ".join(scene.get("highlight_keywords", []))
            st.caption(f"강조 키워드: {kws} | 이미지 프롬프트: {scene.get('visual_prompt', '')}")
            st.markdown("---")
