# 🧠 MeetMind — AI Meeting Intelligence

Transform any meeting into structured intelligence. Transcribe, analyse, and chat with your meetings using local and cloud AI.

---

## ✨ Features

| Feature | Available |
|---|---|
| 🎤 Audio/video transcription | OpenAI Whisper (local, free) |
| 📋 Meeting summary | Mistral AI via LangChain LCEL |
| ✅ Action items extraction | Mistral AI |
| 🔑 Key decisions extraction | Mistral AI |
| ❓ Open questions & follow-ups | Mistral AI |
| 💬 Chat with meeting content (RAG) | ChromaDB + HuggingFace + Mistral |
| 📥 Export PDF report | ReportLab |
| 📁 Meeting history | SQLite persistence |
| 🔐 Login/signup | SQLite auth |
| 🎥 YouTube audio support | yt-dlp |

---

## 🚀 Quick Start

### 1. Prerequisites

**Python 3.10+** and **ffmpeg** are required.

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg -y

# Windows (via Chocolatey)
choco install ffmpeg
```

### 2. Clone / Extract the project

```bash
cd meetmind
```

### 3. Create virtual environment

```bash
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Create a local `.env` file

Create a `.env` file in the project root with your API key:

```env
MISTRAL_API_KEY=your_mistral_api_key
```

No Sarvam API key is required.

> **Note:** The first run will download Whisper's `base` model (~150 MB) and the HuggingFace sentence-transformer model (~90 MB). These are cached locally after the first download.

### 6. Run the app

```bash
streamlit run app.py
```

Open your browser at **http://localhost:8501**

---

## 🔑 API Keys

| Key | Required for | Where to get |
|---|---|---|
| **Mistral AI** | Analysis + Chat | [console.mistral.ai](https://console.mistral.ai) (free tier available) |

API keys are loaded from a local `.env` file. Do not commit `.env` to source control; add it to `.gitignore`.

---



## 📁 Project Structure

```
meetmind/
├── app.py                 # Main Streamlit application
├── requirements.txt
├── README.md
├── .env                   # Local environment variables (not committed)
├── assets/
│   └── style.css          # Custom dark UI theme
├── src/
│   ├── __init__.py
│   ├── transcriber.py     # Whisper transcription
│   ├── youtube_handler.py # yt-dlp YouTube downloader
│   ├── analyzer.py        # LangChain LCEL + Mistral analysis
│   ├── rag_chat.py        # ChromaDB RAG pipeline
│   ├── database.py        # SQLite auth and meetings persistence
│   └── exporter.py        # PDF export
└── exports/               # Runtime report output
```

---

## 📁 Project Structure

```
meetmind/
├── app.py                 # Main Streamlit application
├── requirements.txt
├── README.md
├── assets/
│   └── style.css          # Custom dark UI theme
├── src/
│   ├── __init__.py
│   ├── transcriber.py     # Whisper transcription
│   ├── youtube_handler.py # yt-dlp YouTube downloader
│   ├── analyzer.py        # LangChain LCEL + Mistral analysis
│   ├── rag_chat.py        # ChromaDB RAG pipeline
│   └── exporter.py        # PDF + TXT export
└── exports/               # Generated reports saved here
```

---

## 🛠️ Tech Stack

- **UI**: Streamlit
- **English STT**: OpenAI Whisper (base model, local)
- **LLM Pipeline**: LangChain LCEL
- **LLM**: Mistral Large (via Mistral AI API)
- **Vector DB**: ChromaDB (local)
- **Embeddings**: HuggingFace `all-MiniLM-L6-v2` (local, free)
- **YouTube**: yt-dlp
- **PDF Export**: ReportLab

---

## 💡 Tips

- For long meetings (>1 hour), Whisper may take a few minutes — this is normal.
- The RAG chat works best for specific questions like "Who owns the marketing task?" rather than vague queries.
- Use the `base` Whisper model for speed; change to `small` or `medium` in `transcriber.py` for better accuracy.
- Exported reports are saved in the `exports/` directory.

---

## 🐛 Troubleshooting

**`ffmpeg not found`**: Install ffmpeg (see Prerequisites above).

**`yt-dlp` errors**: Update yt-dlp — `pip install -U yt-dlp`

**Slow transcription**: Normal for large files. Whisper runs on CPU; use a GPU machine for faster results.

**ChromaDB errors**: Delete `/tmp/meetmind_chroma` and restart.

**Mistral API errors**: Verify your API key and check your rate limit at console.mistral.ai.
