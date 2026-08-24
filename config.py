import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.resolve()
TEMP_DIR = BASE_DIR / "temp"
OUTPUT_DIR = BASE_DIR / "output"

# Ensure directories exist
TEMP_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Whisper Speech Recognition Settings (Mac M1 local)
# Models: tiny (ultra-fast ~3x-5x), base (fast & accurate), small, medium
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
WHISPER_CPU_THREADS = int(os.getenv("WHISPER_CPU_THREADS", "4"))

# Ollama Local LLM Settings
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
OLLAMA_FALLBACK_MODEL = "qwen2.5:1.5b"

# Video Cutter & Layout Defaults (Vertical 9:16)
TARGET_ASPECT_RATIO = (9, 16)
OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920

# Target Clip Durations (in seconds) — CS2 complete round selection
MIN_CLIP_DURATION = 35
MAX_CLIP_DURATION = 90
DEFAULT_MAX_CLIPS = 1

# Hardware Video Encoder (Mac M1 VideoToolbox or x264 fallback)
HW_ENCODER = "h264_videotoolbox"

# Anti-Duplicate / Unique Content Shield (Prevents YouTube Content ID duplicate detection)
ENABLE_ANTI_DUPLICATE_SHIELD = os.getenv("ANTI_DUPLICATE", "true").lower() in ("true", "1", "yes")
