import streamlit as st
from radar import get_daily_topics

st.set_page_config(page_title="수호천사형 AI 롱폼 자동화", layout="wide")
st.title("🎬 수호천사형 AI 롱폼 자동화 스튜디오")
st.caption("어디서든 접속 가능한 나만의 경제 롱폼 제작 웹앱")

# Streamlit Cloud Secrets에서 API 키 불러오기
api_key = st.secrets.get("GEMINI_API_KEY", "")

if "topics" not in st.session_state:
    st.session_state.topics = []
if "selected_topic" not in st.session_state:
    st.session_state.selected_topic = None

if not api_key:
    st.warning("설정의 Secrets에 `GEMINI_API_KEY`를 먼저 등록해 주세요.")
    st.stop()

st.subheader("1단계: 오늘의 추천 주제 3선")
if st.button("📡 오늘 영상 만들어줘 (추천 주제 3선 뽑기)", type="primary"):
    with st.spinner("오늘 잘 터질 주제를 분석 중입니다..."):
        st.session_state.topics = get_daily_topics(api_key)
        st.session_state.selected_topic = None

if st.session_state.topics:
    cols = st.columns(3)
    for idx, topic in enumerate(st.session_state.topics):
        with cols[idx]:
            st.markdown(f"### [{topic.get('category', '')}]")
            st.markdown(f"**{topic.get('title', '')}**")
            st.info(f"🎣 훅: {topic.get('hook', '')}")
            st.write(f"**추천 이유:** {topic.get('reason', '')}")
            st.caption(f"핵심 관점: {topic.get('angle', '')}")
            if st.button(f"이 주제로 제작 시작 ({idx+1}번)", key=f"sel_{idx}"):
                st.session_state.selected_topic = topic

if st.session_state.selected_topic:
    st.success(f"✅ 선택된 주제: **{st.session_state.selected_topic['title']}**")
    st.write("다음 단계: **[2단계] 10~15분 대본 + 자막 위치 자동 설계**로 이어집니다!")
