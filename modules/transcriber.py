import os
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from faster_whisper import WhisperModel

try:
    from config import TEMP_DIR, WHISPER_MODEL_SIZE, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE, WHISPER_CPU_THREADS
except ImportError:
    TEMP_DIR = Path(__file__).parent.parent / "temp"
    WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "small")
    WHISPER_DEVICE = "cpu"
    WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    WHISPER_CPU_THREADS = int(os.getenv("WHISPER_CPU_THREADS", "4"))

@dataclass
class WordTimestamp:
    """Represents a single word timestamp."""
    word: str
    start: float
    end: float
    probability: float

@dataclass
class TranscriptSegment:
    """
    Represents a single transcribed speech segment with start/end bounds and text.
    """
    id: int
    start: float
    end: float
    text: str
    words: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "start": round(self.start, 2),
            "end": round(self.end, 2),
            "text": self.text,
            "words": self.words
        }

@dataclass
class TranscriptionResult:
    """
    Complete container for audio transcription results.
    """
    audio_path: str
    language: str
    language_probability: float
    duration: float
    has_speech: bool
    segments: list[TranscriptSegment]

    def to_dict(self) -> dict:
        return {
            "audio_path": self.audio_path,
            "language": self.language,
            "language_probability": round(self.language_probability, 4),
            "duration": round(self.duration, 2),
            "has_speech": self.has_speech,
            "segments": [seg.to_dict() for seg in self.segments]
        }

class TranscriptionError(Exception):
    """Custom exception raised when transcription fails."""
    pass

def format_timestamp_srt(seconds: float) -> str:
    """
    Converts float seconds to SRT timestamp string format (HH:MM:SS,mmm).
    Example: 75.5 -> '00:01:15,500'
    """
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds % 1) * 1000))
    if millis >= 1000:
        secs += 1
        millis = 0
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"

def transcribe_audio(
    audio_path: Path, 
    model_size: Optional[str] = None,
    progress_callback=None
) -> TranscriptionResult:
    """
    Transcribes audio file locally on Mac M1 using faster-whisper.
    
    Args:
        audio_path: Path to local audio file (WAV/MP3/M4A)
        model_size: Model size ('tiny', 'base', 'small', 'medium'). Defaults to config.WHISPER_MODEL_SIZE
        progress_callback: Optional callable(percent, message) for real-time progress updates
        
    Returns:
        TranscriptionResult dataclass containing language, speech status, and timecoded segments.
    """
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise TranscriptionError(f"Audio file not found: '{audio_path}'")

    selected_model = model_size or os.getenv("WHISPER_MODEL", WHISPER_MODEL_SIZE)
    print(f"🎙️ Loading local Whisper model '{selected_model}' on CPU...")
    if progress_callback:
        progress_callback(36, f"Whisper '{selected_model}' modeli yuklanmoqda...")

    try:
        model = WhisperModel(
            model_size_or_path=selected_model,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
            cpu_threads=WHISPER_CPU_THREADS
        )
    except Exception as e:
        raise TranscriptionError(f"Failed to load Whisper model '{selected_model}': {e}")

    print(f"⚡ Transcribing audio '{audio_path.name}'...")
    if progress_callback:
        progress_callback(38, f"⚡ Nutq aniqlanmoqda ('{audio_path.name}')...")

    try:
        segments_gen, info = model.transcribe(
            str(audio_path),
            beam_size=5,
            word_timestamps=True,
            language=None
        )

        total_duration = info.duration if info.duration else 0.0
        segments = []
        last_reported_pct = 38

        for idx, seg in enumerate(segments_gen):
            word_list = []
            if seg.words:
                for w in seg.words:
                    word_list.append({
                        "word": w.word.strip(),
                        "start": round(w.start, 2),
                        "end": round(w.end, 2),
                        "probability": round(w.probability, 2)
                    })

            segments.append(
                TranscriptSegment(
                    id=idx,
                    start=round(seg.start, 2),
                    end=round(seg.end, 2),
                    text=seg.text.strip(),
                    words=word_list
                )
            )

            # Report real-time sub-progress during transcription (38% -> 52%)
            if progress_callback and total_duration > 0:
                seg_progress = min(seg.end / total_duration, 1.0)
                current_pct = 38 + int(seg_progress * 14)  # 38% to 52%
                if current_pct > last_reported_pct:
                    last_reported_pct = current_pct
                    mins_done = int(seg.end // 60)
                    mins_total = int(total_duration // 60)
                    progress_callback(
                        current_pct,
                        f"⚡ Nutq aniqlanmoqda... {mins_done}/{mins_total} daqiqa ({len(segments)} segment)"
                    )

        # Detect speech presence (has_speech is True if speech text was found)
        has_speech = len(segments) > 0 and any(len(s.text) > 0 for s in segments)

        result = TranscriptionResult(
            audio_path=str(audio_path.resolve()),
            language=info.language if info.language else "unknown",
            language_probability=info.language_probability if info.language_probability else 0.0,
            duration=total_duration,
            has_speech=has_speech,
            segments=segments
        )

        print(f"✅ Transcription complete. Speech detected: {has_speech} ({len(segments)} segments)")
        if progress_callback:
            progress_callback(53, f"✅ Transkripsiya tugadi! ({len(segments)} segment topildi)")
        return result

    except Exception as e:
        raise TranscriptionError(f"Transcription failed for '{audio_path.name}': {e}")

def save_transcript_as_json(result: TranscriptionResult, output_path: Path) -> Path:
    """
    Saves transcription result as a structured JSON file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)
        
    print(f"💾 Saved transcript JSON: {output_path.name}")
    return output_path

def save_transcript_as_srt(result: TranscriptionResult, output_path: Path) -> Path:
    """
    Saves transcription segments as a standard SRT subtitle file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    for idx, seg in enumerate(result.segments, start=1):
        start_srt = format_timestamp_srt(seg.start)
        end_srt = format_timestamp_srt(seg.end)
        lines.append(str(idx))
        lines.append(f"{start_srt} --> {end_srt}")
        lines.append(seg.text)
        lines.append("") # Blank line separator

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"💾 Saved transcript SRT: {output_path.name}")
    return output_path

def generate_formatted_transcript_text(segments: list[TranscriptSegment]) -> str:
    """Formats transcript segments with timestamps for LLM prompt analysis."""
    lines = []
    for seg in segments:
        hrs = int(seg.start // 3600)
        mins = int((seg.start % 3600) // 60)
        secs = int(seg.start % 60)
        start_str = f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs > 0 else f"{mins:02d}:{secs:02d}"
        
        hrs_e = int(seg.end // 3600)
        mins_e = int((seg.end % 3600) // 60)
        secs_e = int(seg.end % 60)
        end_str = f"{hrs_e:02d}:{mins_e:02d}:{secs_e:02d}" if hrs_e > 0 else f"{mins_e:02d}:{secs_e:02d}"
        
        lines.append(f"[{start_str} - {end_str}] {seg.text}")
    return "\n".join(lines)
