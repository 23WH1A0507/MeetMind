import streamlit as st
import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="MeetMind — AI Meeting Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load custom CSS
with open("assets/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

from src.transcriber import transcribe_audio
from src.youtube_handler import download_youtube_audio
from src.analyzer import analyze_meeting
from src.rag_chat import MeetingRAG
from src.exporter import export_pdf, export_txt
from src.database import init_db, signup_user, login_user, save_meeting, get_user_meetings, get_meeting, search_meetings, delete_meeting

# Initialize database
init_db()

# ─── Session State Init ───────────────────────────────────────────────────────
def init_state():
    defaults = {
        "user_id": None,
        "username": None,
        "transcript": None,
        "analysis": None,
        "rag": None,
        "chat_history": [],
        "audio_path": None,
        "processing": False,
        "tab": "upload",
        "language": "english",
        "meeting_title": "Meeting",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ─── Login / Signup UI ────────────────────────────────────────────────────────
if not st.session_state.user_id:
    # Spacer
    st.markdown("")
    st.markdown("")
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col2:
        st.markdown("<h1 style='text-align: center; font-size: 48px; margin-bottom: 8px;'>🧠</h1>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center; margin: 0 0 4px 0;'>MeetMind</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #7B8096; margin: 0 0 24px 0;'>AI Meeting Intelligence</p>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #00D4AA; font-style: italic; margin: 0 0 24px 0; font-size: 13px;'>\"Transforming spoken content into searchable knowledge and actionable insights\"</p>", unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("")
        
        # Toggle between login and signup
        auth_mode = st.radio("", ["🔐 LOG IN", "📝 SIGN UP"], horizontal=True, label_visibility="collapsed")
        
        st.markdown("")
        
        if auth_mode == "🔐 LOG IN":
            st.markdown("<h3 style='text-align: center; margin: 0 0 20px 0;'>Welcome Back</h3>", unsafe_allow_html=True)
            login_username = st.text_input("Username", key="login_user", placeholder="Your username")
            login_password = st.text_input("Password", type="password", key="login_pass", placeholder="Your password")
            
            st.markdown("")
            
            if st.button("🔓 Log In", use_container_width=True, type="primary"):
                if login_username and login_password:
                    success, msg, user_id = login_user(login_username, login_password)
                    if success:
                        st.session_state.user_id = user_id
                        st.session_state.username = login_username
                        st.success("✅ Logged in!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")
                else:
                    st.error("❌ Please fill in all fields")
        
        else:
            st.markdown("<h3 style='text-align: center; margin: 0 0 20px 0;'>Create Account</h3>", unsafe_allow_html=True)
            signup_username = st.text_input("Username", key="signup_user", placeholder="3+ characters")
            signup_email = st.text_input("Email", key="signup_email", placeholder="your@email.com")
            signup_password = st.text_input("Password", type="password", key="signup_pass", placeholder="6+ characters")
            
            st.markdown("")
            
            if st.button("✨ Create Account", use_container_width=True, type="primary"):
                if signup_username and signup_email and signup_password:
                    success, msg = signup_user(signup_username, signup_email, signup_password)
                    if success:
                        st.success("✅ Account created! Please log in.")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")
                else:
                    st.error("❌ Please fill in all fields")
    
    st.stop()

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <span class="brand-icon">🧠</span>
        <span class="brand-name">MeetMind</span>
    </div>
    <p class="brand-tagline">AI Meeting Intelligence</p>
    <hr class="sidebar-divider">
    """, unsafe_allow_html=True)
    st.markdown(f"**👤 {st.session_state.username}**")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.user_id = None
        st.session_state.username = None
        st.session_state.clear()
        st.rerun()
    st.session_state.language = "english"

    if st.session_state.analysis:
        st.markdown("---")
        st.markdown("### 📥 Export")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📄 PDF", use_container_width=True):
                path = export_pdf(
                    st.session_state.meeting_title,
                    st.session_state.transcript,
                    st.session_state.analysis
                )
                with open(path, "rb") as f:
                    st.download_button("⬇ Download PDF", f, file_name="meeting_report.pdf",
                                       mime="application/pdf", use_container_width=True)
        with col2:
            if st.button("📝 TXT", use_container_width=True):
                path = export_txt(
                    st.session_state.meeting_title,
                    st.session_state.transcript,
                    st.session_state.analysis
                )
                with open(path, "rb") as f:
                    st.download_button("⬇ Download TXT", f, file_name="meeting_report.txt",
                                       mime="text/plain", use_container_width=True)

# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🧠 <span class="gradient-text">MeetMind</span></h1>
    <p class="header-sub">Transform any meeting into structured intelligence — transcribe, summarise, and chat with your meetings.</p>
</div>
""", unsafe_allow_html=True)

# ─── Navigation Tabs ──────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📁 Upload & Transcribe", "📊 Analysis", "💬 Chat with Meeting", "📋 History"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — UPLOAD & TRANSCRIBE
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("### Input Source")

    input_mode = st.radio(
        "Choose input",
        ["🎥 YouTube URL", "📂 Upload File"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if input_mode == "🎥 YouTube URL":
        yt_url = st.text_input(
            "YouTube URL",
            placeholder="https://www.youtube.com/watch?v=...",
            label_visibility="visible"
        )
        meeting_title_input = st.text_input("Meeting Title (optional)", placeholder="e.g. Q3 Planning Call")

        if st.button("🚀 Transcribe from YouTube", type="primary", use_container_width=True):
            if not yt_url:
                st.error("Please enter a YouTube URL.")
            else:
                st.session_state.meeting_title = meeting_title_input or "YouTube Meeting"
                with st.spinner("⬇️ Downloading audio from YouTube..."):
                    audio_path = download_youtube_audio(yt_url)
                    if audio_path:
                        st.session_state.audio_path = audio_path
                        st.success(f"✅ Audio downloaded: `{Path(audio_path).name}`")
                    else:
                        st.error("Failed to download audio. Check URL or install yt-dlp.")

    else:
        uploaded_file = st.file_uploader(
            "Upload audio or video",
            type=["mp3", "mp4", "wav", "m4a", "ogg", "webm", "mkv"],
            label_visibility="visible"
        )
        meeting_title_input = st.text_input("Meeting Title (optional)", placeholder="e.g. Product Review")

        if uploaded_file:
            audio_path = f"/tmp/{uploaded_file.name}"
            with open(audio_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.session_state.audio_path = audio_path
            st.success(f"✅ File ready: `{uploaded_file.name}` ({uploaded_file.size // 1024} KB)")
            st.session_state.meeting_title = meeting_title_input or uploaded_file.name

    st.markdown("---")

    # Transcribe Button
    if st.session_state.audio_path:
        if st.button("🎤 Start Transcription + Analysis", type="primary", use_container_width=True):
            if not os.environ.get("MISTRAL_API_KEY"):
                st.error("Mistral AI API key is required for analysis and chat.")
            else:
                progress = st.progress(0, text="Starting transcription...")

                with st.spinner("🎤 Transcribing audio..."):
                    progress.progress(20, text="Transcribing with AI...")
                    transcript = transcribe_audio(
                        st.session_state.audio_path,
                        language=st.session_state.language
                    )
                    st.session_state.transcript = transcript
                    progress.progress(50, text="Transcription complete! Analysing...")

                with st.spinner("🔍 Analysing meeting content..."):
                    analysis = analyze_meeting(transcript, os.environ.get("MISTRAL_API_KEY", ""))
                    st.session_state.analysis = analysis
                    progress.progress(80, text="Building RAG knowledge base...")

                with st.spinner("🗄️ Indexing meeting for chat..."):
                    rag = MeetingRAG()
                    rag.index_transcript(transcript, st.session_state.meeting_title)
                    st.session_state.rag = rag
                    st.session_state.chat_history = []
                    progress.progress(100, text="Done!")

                # Save meeting to database
                save_meeting(
                    st.session_state.user_id,
                    st.session_state.meeting_title,
                    transcript,
                    analysis.get("summary", ""),
                    analysis
                )

                st.success("✅ Meeting fully processed! Switch to Analysis or Chat tabs.")
                time.sleep(1)
                st.rerun()

    # Show transcript if available
    if st.session_state.transcript:
        with st.expander("📜 Full Transcript", expanded=False):
            st.text_area("", st.session_state.transcript, height=300, label_visibility="collapsed")
            st.caption(f"Word count: {len(st.session_state.transcript.split()):,}")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    if not st.session_state.analysis:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-icon">📊</div>
            <h3>No analysis yet</h3>
            <p>Upload a meeting recording and run transcription to see the analysis here.</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        a = st.session_state.analysis

        st.markdown(f"## 📋 {st.session_state.meeting_title}")
        st.markdown(f"*Analysed {len(st.session_state.transcript.split()):,} words*")

        # Summary
        st.markdown("### 🗒️ Meeting Summary")
        st.markdown(f"""<div class="analysis-card summary-card">{a.get('summary', 'N/A')}</div>""",
                    unsafe_allow_html=True)

        col1, col2 = st.columns(2)

        with col1:
            # Action Items
            st.markdown("### ✅ Action Items")
            actions = a.get("action_items", [])
            if actions:
                for i, item in enumerate(actions, 1):
                    owner = item.get("owner", "TBD")
                    deadline = item.get("deadline", "No deadline")
                    task = item.get("task", str(item))
                    st.markdown(f"""
                    <div class="action-item">
                        <div class="action-num">{i}</div>
                        <div class="action-body">
                            <p class="action-task">{task}</p>
                            <div class="action-meta">
                                <span class="tag tag-owner">👤 {owner}</span>
                                <span class="tag tag-deadline">📅 {deadline}</span>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No action items identified.")

            # Open Questions
            st.markdown("### ❓ Open Questions & Follow-ups")
            questions = a.get("open_questions", [])
            if questions:
                for q in questions:
                    st.markdown(f"""<div class="question-item">🔍 {q}</div>""", unsafe_allow_html=True)
            else:
                st.info("No open questions identified.")

        with col2:
            # Key Decisions
            st.markdown("### 🔑 Key Decisions")
            decisions = a.get("key_decisions", [])
            if decisions:
                for d in decisions:
                    st.markdown(f"""<div class="decision-item">✅ {d}</div>""", unsafe_allow_html=True)
            else:
                st.info("No key decisions identified.")

            # Sentiment / tone (if present)
            if a.get("meeting_tone"):
                st.markdown("### 🎭 Meeting Tone")
                st.markdown(f"""<div class="tone-card">{a['meeting_tone']}</div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — RAG CHAT
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    if not st.session_state.rag:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-icon">💬</div>
            <h3>No meeting indexed yet</h3>
            <p>Process a meeting first, then return here to chat with it.</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("### 💬 Chat with Your Meeting")
        st.caption("Ask anything about this meeting — decisions, action items, who said what, etc.")

        # Chat history
        chat_container = st.container()
        with chat_container:
            for msg in st.session_state.chat_history:
                role = msg["role"]
                content = msg["content"]
                if role == "user":
                    st.markdown(f"""<div class="chat-bubble user-bubble">👤 {content}</div>""",
                                unsafe_allow_html=True)
                else:
                    st.markdown(f"""<div class="chat-bubble bot-bubble">🧠 {content}</div>""",
                                unsafe_allow_html=True)

        # Suggested questions
        if not st.session_state.chat_history:
            st.markdown("**💡 Try asking:**")
            suggestions = [
                "What were the main decisions made?",
                "List all action items with owners",
                "What topics were discussed?",
                "Any unresolved issues?",
            ]
            cols = st.columns(2)
            for i, s in enumerate(suggestions):
                with cols[i % 2]:
                    if st.button(s, key=f"sug_{i}", use_container_width=True):
                        st.session_state.chat_history.append({"role": "user", "content": s})
                        with st.spinner("Thinking..."):
                            answer = st.session_state.rag.chat(
                                s, st.session_state.chat_history[:-1],
                                os.environ.get("MISTRAL_API_KEY", "")
                            )
                        st.session_state.chat_history.append({"role": "assistant", "content": answer})
                        st.rerun()

        # Input
        user_input = st.chat_input("Ask about your meeting...")
        if user_input:
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            with st.spinner("🧠 Searching meeting knowledge..."):
                answer = st.session_state.rag.chat(
                    user_input, st.session_state.chat_history[:-1],
                    os.environ.get("MISTRAL_API_KEY", "")
                )
            st.session_state.chat_history.append({"role": "assistant", "content": answer})
            st.rerun()

        if st.session_state.chat_history:
            if st.button("🗑️ Clear Chat", use_container_width=False):
                st.session_state.chat_history = []
                st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — MEETING HISTORY
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("### 📋 Your Meeting History")

    col1, col2 = st.columns([3, 1])
    with col1:
        search_query = st.text_input("🔍 Search meetings", placeholder="Search by title or content...")
    with col2:
        if st.button("🔄 Refresh"):
            st.rerun()

    if search_query:
        meetings = search_meetings(st.session_state.user_id, search_query)
    else:
        meetings = get_user_meetings(st.session_state.user_id)

    if not meetings:
        st.info("No meetings yet. Process your first meeting above!")
    else:
        for meeting in meetings:
            with st.expander(f"📅 {meeting['title']} · {meeting['created_at'][:10]}", expanded=False):
                st.markdown(f"**Summary:**\n{meeting['summary'][:300]}...")

                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("� Export PDF", key=f"pdf_{meeting['id']}"):
                        full_meeting = get_meeting(meeting['id'], st.session_state.user_id)
                        if full_meeting:
                            path = export_pdf(
                                full_meeting['title'],
                                full_meeting['transcript'],
                                full_meeting['analysis']
                            )
                            with open(path, "rb") as f:
                                st.download_button("⬇ Download", f, file_name=f"{full_meeting['title']}.pdf",
                                                 mime="application/pdf")
                        else:
                            st.error("Unable to load meeting details for export.")

                with col2:
                    if st.button("🗑️ Delete", key=f"del_{meeting['id']}"):
                        if delete_meeting(meeting['id'], st.session_state.user_id):
                            st.success("Meeting deleted!")
                            st.rerun()
                        else:
                            st.error("Could not delete meeting.")
