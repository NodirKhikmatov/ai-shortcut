# 🚀 Mac M1 Complete Setup Guide for YouTube-to-Shorts Cutter

This step-by-step guide installs all 100% free, local, ARM64 Apple Silicon native tools for Mac M1/M2/M3 without Docker or paid APIs.

---

## 1. Create Project Directory

```bash
mkdir -p ~/youtube-shortcut
cd ~/youtube-shortcut
```

---

## 2. Install System Tools via Homebrew (FFmpeg & Ollama)

If Homebrew is not installed on your Mac, run:
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Install native ARM64 `ffmpeg` (with Apple Silicon `h264_videotoolbox` hardware acceleration) and `ollama`:

```bash
brew install ffmpeg
brew install ollama
```

---

## 3. Start Ollama & Download Local Qwen Model

Start the Ollama local AI server:
```bash
brew services start ollama
```
*(Alternatively, you can launch it manually by running `ollama serve` in a terminal window)*

Download the optimal Qwen 2.5 local model for Mac Apple Silicon:

```bash
# Recommended for Mac M1 (16GB+ RAM):
ollama pull qwen2.5:7b

# Lightweight alternative for Mac M1 (8GB RAM):
# ollama pull qwen2.5:3b
```

---

## 4. Create Python Virtual Environment & Install Dependencies

Create an isolated ARM64 Python environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install Python dependencies (with native Apple Silicon wheels):

```bash
pip install --upgrade pip
pip install yt-dlp faster-whisper ollama ffmpeg-python pydantic rich streamlit
```

---

## 5. Verification Commands

Run these single-line terminal commands to verify every dependency is installed and operational:

```bash
# 1. Verify FFmpeg installation & VideoToolbox M1 Hardware Acceleration support
ffmpeg -version | head -n 1
ffmpeg -encoders 2>&1 | grep -i videotoolbox

# 2. Verify yt-dlp
./venv/bin/yt-dlp --version

# 3. Verify Python Packages (Whisper, Ollama, Streamlit, FFmpeg bindings)
./venv/bin/python -c "import yt_dlp, faster_whisper, ollama, ffmpeg, rich, streamlit; print('✅ All Python modules verified successfully!')"

# 4. Verify Ollama Service & Local Qwen Model
ollama --version
ollama list
```
