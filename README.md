# 🎬 Local YouTube-to-Shorts Video Cutter (Mac M1)

A 100% free, local-only YouTube-to-Shorts automated video generator for Mac M1/M2/M3 (Apple Silicon).

- 📥 Downloads YouTube videos locally via **yt-dlp**.
- 🎙️ Transcribes speech with word-level timestamps using **faster-whisper** (local).
- 🧠 Detects viral hooks and cuts clips using **Ollama** with local **Qwen2.5**.
- 📐 Converts 16:9 widescreen to vertical **9:16 (1080x1920)** with blurred dynamic backgrounds using **FFmpeg**.
- 💬 Burns styled dynamic subtitles (**ASS format**) positioned for TikTok, IG Reels, and YouTube Shorts.
- ⚡ Accelerated by Mac Apple Silicon **VideoToolbox** hardware encoding.

---

## 🛠️ Prerequisites & Setup on Mac M1

### 1. Install System Tools (Homebrew)
Open your Mac Terminal and install `ffmpeg` and `ollama`:

```bash
brew install ffmpeg
brew install ollama
```

### 2. Download Local Qwen Model via Ollama
Start Ollama and pull the recommended Qwen model:

```bash
ollama serve
# In another terminal window:
ollama pull qwen2.5:7b
```
*(If short on RAM, you can use `ollama pull qwen2.5:3b`)*

---

## 🚀 Quick Start

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Option A: Run via Terminal CLI
```bash
python main.py "https://www.youtube.com/watch?v=YOUR_VIDEO_ID"
```

Or run interactively:
```bash
python main.py
```

### 3. Option B: Run via Browser Web UI
```bash
streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser to paste YouTube URLs, preview vertical videos, and download ready MP4 clips directly!

---

## 📂 Project Architecture

```
youtube-shortcut/
├── config.py                 # System paths and settings
├── main.py                   # CLI runner
├── app.py                    # Streamlit Web UI app
├── requirements.txt          # Python dependencies
├── modules/
│   ├── downloader.py         # yt-dlp downloader
│   ├── transcriber.py        # faster-whisper speech recognition
│   ├── clip_selector.py      # Ollama + Qwen segment analyzer
│   ├── subtitle_builder.py   # Styled ASS subtitle builder
│   └── video_processor.py    # FFmpeg 9:16 vertical crop & sub burn
├── temp/                     # Temporary downloads and subtitle scripts
└── output/                   # Rendered 9:16 Shorts MP4 files
```

---

## 🔒 Privacy & Cost
- **0$ Cost**: No OpenAI keys or cloud APIs required.
- **100% Local**: All processing, speech recognition, LLM inference, and video encoding happen completely on your Mac.
