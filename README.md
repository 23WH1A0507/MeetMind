# 🧠 MeetMind | AI-Powered Meeting Intelligence Platform

MeetMind is an AI-powered meeting intelligence platform that transforms meeting recordings into structured insights. Upload audio/video files or process meeting content, generate summaries, extract action items and key decisions, and interact with meeting knowledge through a Retrieval-Augmented Generation (RAG) chatbot.

---

## ✨ Features

* 🎤 Audio & Video Transcription using OpenAI Whisper
* 📋 AI-Generated Meeting Summaries
* ✅ Automatic Action Item Extraction
* 🔑 Key Decision Identification
* ❓ Open Questions & Follow-Ups Detection
* 💬 Chat with Meeting Content using RAG
* 📥 Export Meeting Reports as PDF
* 📁 Meeting History Management
* 🔐 User Authentication (Login & Signup)
* 🎥 YouTube Audio Processing Support

---

## 🏗️ Architecture

Audio / Video Input
↓
Whisper Transcription
↓
Mistral AI Analysis
↓
Summary + Decisions + Action Items
↓
ChromaDB Vector Storage
↓
RAG Chat Interface

---

## 🚀 Quick Start

### 1. Prerequisites

* Python 3.10+
* FFmpeg

#### macOS

```bash
brew install ffmpeg
```

#### Ubuntu / Debian

```bash
sudo apt update
sudo apt install ffmpeg -y
```

#### Windows (Chocolatey)

```bash
choco install ffmpeg
```

---

### 2. Clone Repository

```bash
git clone https://github.com/your-username/MeetMind.git
cd MeetMind
```

---

### 3. Create Virtual Environment

```bash
python -m venv venv
```

#### Activate Environment

Windows

```bash
venv\Scripts\activate
```

macOS / Linux

```bash
source venv/bin/activate
```

---

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```env
MISTRAL_API_KEY=your_mistral_api_key
```

---

### 6. Run Application

```bash
streamlit run app.py
```

Open:

```text
http://localhost:8501
```

---

## 🔑 API Requirements

| Service    | Purpose                     |
| ---------- | --------------------------- |
| Mistral AI | Meeting Analysis & RAG Chat |

API keys are loaded from a local `.env` file.

Never commit `.env` files to source control.

---

## 📂 Project Structure

```text
meetmind/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── assets/
│   └── style.css
│
├── src/
│   ├── __init__.py
│   ├── transcriber.py
│   ├── youtube_handler.py
│   ├── analyzer.py
│   ├── rag_chat.py
│   ├── database.py
│   └── exporter.py
│
├── exports/
│
└── .env
```

---

## 🛠️ Tech Stack

### Frontend

* Streamlit

### AI & NLP

* OpenAI Whisper
* Mistral AI
* LangChain LCEL

### Retrieval-Augmented Generation (RAG)

* ChromaDB
* HuggingFace Embeddings
* all-MiniLM-L6-v2

### Database

* SQLite

### Additional Tools

* yt-dlp
* ReportLab

---

## 💡 Key Highlights

* End-to-end AI meeting assistant
* Local speech-to-text processing
* Semantic search using vector embeddings
* Retrieval-Augmented Generation (RAG)
* Persistent meeting storage
* Automated PDF report generation
* YouTube meeting processing support

---

## ⚠️ First Run Notes

The first application launch downloads:

* Whisper Base Model (~150 MB)
* Sentence Transformer Model (~90 MB)

These models are cached locally and downloaded only once.

---

## 🐛 Troubleshooting

### FFmpeg Not Found

Verify FFmpeg installation and ensure it is added to system PATH.

### Slow Transcription

Large meeting files may take several minutes to process, especially on CPU-only systems.

### yt-dlp Issues

```bash
pip install -U yt-dlp
```

### Mistral API Errors

Verify your API key and available quota.

### ChromaDB Issues

Delete the local ChromaDB storage directory and restart the application.

---

## 🚀 Future Enhancements

* Multi-language transcription
* Speaker diarization
* Cloud deployment support
* Team collaboration features
* Meeting sentiment analysis
* Calendar integration

---

## 👨‍💻 Author

Pravallika K

AI-Powered Meeting Intelligence using Whisper, LangChain, Mistral AI, ChromaDB, SQLite, and Streamlit.
