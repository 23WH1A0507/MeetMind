import streamlit as st
import os
import json
import time
from pathlib import Path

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

# ─── Session State Init ───────────────────────────────────────────────────────
def init_state():
    defaults = {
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

    st.markdown("### ⚙️ Settings")
    language = st.selectbox(
        "Meeting Language",
        ["English", "Hindi / Hinglish"],
        help="English → Whisper AI (local)\nHindi/Hinglish → Sarvam AI"
    )
    st.session_state.language = language.lower().split()[0]

    st.markdown("---")
    st.markdown("""
    <div class="sidebar-tech">
        <p class="tech-label">POWERED BY</p>
        <div class="tech-chips">
            <span class="chip">🎤 Whisper</span>
            <span class="chip">🇮🇳 Sarvam AI</span>
            <span class="chip">⛓️ LangChain</span>
            <span class="chip">🤖 Mistral</span>
            <span class="chip">🗄️ ChromaDB</span>
            <span class="chip">🤗 HuggingFace</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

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
tab1, tab2, tab3 = st.tabs(["📁 Upload & Transcribe", "📊 Analysis", "💬 Chat with Meeting"])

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

    col_input, col_info = st.columns([2, 1])

    with col_input:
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

    with col_info:
        st.markdown("""
        <div class="info-card">
            <p class="info-title">🌐 Supported</p>
            <ul class="info-list">
                <li>MP3, MP4, WAV, M4A</li>
                <li>OGG, WebM, MKV</li>
                <li>YouTube links</li>
                <li>English, Hindi, Hinglish</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Transcribe Button
    if st.session_state.audio_path:
        sarvam_key = ""
        if st.session_state.language == "hindi":
            sarvam_key = st.text_input(
                "🔑 Sarvam AI API Key (required for Hindi/Hinglish)",
                type="password",
                placeholder="sk-..."
            )

        mistral_key = st.text_input(
            "🔑 Mistral AI API Key (required for analysis & chat)",
            type="password",
            placeholder="Enter your Mistral API key"
        )

        if st.button("🎤 Start Transcription + Analysis", type="primary", use_container_width=True):
            if st.session_state.language == "hindi" and not sarvam_key:
                st.error("Sarvam AI API key is required for Hindi/Hinglish transcription.")
            elif not mistral_key:
                st.error("Mistral AI API key is required for analysis and chat.")
            else:
                os.environ["MISTRAL_API_KEY"] = mistral_key
                if sarvam_key:
                    os.environ["SARVAM_API_KEY"] = sarvam_key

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
                    analysis = analyze_meeting(transcript, mistral_key)
                    st.session_state.analysis = analysis
                    progress.progress(80, text="Building RAG knowledge base...")

                with st.spinner("🗄️ Indexing meeting for chat..."):
                    rag = MeetingRAG()
                    rag.index_transcript(transcript, st.session_state.meeting_title)
                    st.session_state.rag = rag
                    st.session_state.chat_history = []
                    progress.progress(100, text="Done!")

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
