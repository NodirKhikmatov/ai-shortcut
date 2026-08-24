import os
import re
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional, Union
from modules.video_processor import escape_ffmpeg_path, HW_ENCODER

try:
    from config import TEMP_DIR
except ImportError:
    TEMP_DIR = Path(__file__).parent.parent / "temp"

@dataclass
class SubtitleChunk:
    """Represents a short subtitle text phrase with relative timestamps."""
    start: float
    end: float
    text: str

class SubtitleError(Exception):
    """Custom exception raised when subtitle building or processing fails."""
    pass

def split_text_into_short_lines(text: str, max_words: int = 5, max_chars: int = 28) -> list[str]:
    """
    Splits long sentences into short, punchy phrases ideal for mobile video viewports.
    
    Example:
    'Welcome to today's tutorial on building local AI tools on Mac M1'
    -> ['Welcome to today's tutorial', 'on building local AI tools', 'on Mac M1']
    """
    words = text.strip().split()
    if not words:
        return []

    lines = []
    current_line = []
    current_char_count = 0

    for word in words:
        word_len = len(word)
        if current_line and (len(current_line) >= max_words or current_char_count + word_len + 1 > max_chars):
            lines.append(" ".join(current_line))
            current_line = [word]
            current_char_count = word_len
        else:
            current_line.append(word)
            current_char_count += (word_len + 1)

    if current_line:
        lines.append(" ".join(current_line))

    return lines

def format_ass_timestamp(seconds: float) -> str:
    """
    Converts float seconds into ASS format timecode string (H:MM:SS.cs).
    Example: 65.25 -> '0:01:05.25'
    """
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(round((seconds % 1) * 100))
    if centis >= 100:
        secs += 1
        centis = 0
    return f"{hrs}:{mins:02d}:{secs:02d}.{centis:02d}"

def format_srt_timestamp(seconds: float) -> str:
    """
    Converts float seconds into SRT format timecode string (HH:MM:SS,mmm).
    Example: 65.25 -> '00:01:05,250'
    """
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds % 1) * 1000))
    if millis >= 1000:
        secs += 1
        millis = 0
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"

def generate_clip_srt_subtitles(
    transcript_segments: Union[dict, list],
    clip_start: float,
    clip_end: float,
    output_path: Path,
    uppercase: bool = True
) -> Path:
    """
    Generates relative SRT subtitles for a specific clip timeframe.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    segments = []
    if isinstance(transcript_segments, dict) and "segments" in transcript_segments:
        segments = transcript_segments["segments"]
    elif isinstance(transcript_segments, list):
        segments = transcript_segments

    clip_chunks: list[SubtitleChunk] = []
    
    for seg in segments:
        if isinstance(seg, dict):
            s_start = float(seg.get("start", 0.0))
            s_end = float(seg.get("end", 0.0))
            raw_text = str(seg.get("text", "")).strip()
        else:
            s_start = float(getattr(seg, "start", 0.0))
            s_end = float(getattr(seg, "end", 0.0))
            raw_text = str(getattr(seg, "text", "")).strip()

        if s_end >= clip_start and s_start <= clip_end and raw_text:
            rel_start = max(0.0, s_start - clip_start)
            rel_end = min(clip_end - clip_start, s_end - clip_start)
            duration = rel_end - rel_start

            if duration > 0.1:
                lines = split_text_into_short_lines(raw_text, max_words=5, max_chars=28)
                num_lines = len(lines)
                line_duration = duration / max(1, num_lines)

                for i, line in enumerate(lines):
                    sub_start = rel_start + (i * line_duration)
                    sub_end = rel_start + ((i + 1) * line_duration)
                    clip_chunks.append(SubtitleChunk(start=sub_start, end=sub_end, text=line))

    srt_lines = []
    for idx, chunk in enumerate(clip_chunks, start=1):
        start_str = format_srt_timestamp(chunk.start)
        end_str = format_srt_timestamp(chunk.end)
        display_text = chunk.text.upper() if uppercase else chunk.text
        srt_lines.append(str(idx))
        srt_lines.append(f"{start_str} --> {end_str}")
        srt_lines.append(display_text)
        srt_lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))

    print(f"📝 Generated relative SRT subtitles ({len(clip_chunks)} lines): {output_path.name}")
    return output_path

def generate_clip_ass_subtitles(
    transcript_segments: Union[dict, list],
    clip_start: float,
    clip_end: float,
    output_path: Path,
    fontsize: int = 54,
    margin_v: int = 320,
    uppercase: bool = True
) -> Path:
    """
    Generates styled ASS subtitles for a specific clip timeframe.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    segments = []
    if isinstance(transcript_segments, dict) and "segments" in transcript_segments:
        segments = transcript_segments["segments"]
    elif isinstance(transcript_segments, list):
        segments = transcript_segments

    clip_chunks: list[SubtitleChunk] = []
    
    for seg in segments:
        if isinstance(seg, dict):
            s_start = float(seg.get("start", 0.0))
            s_end = float(seg.get("end", 0.0))
            raw_text = str(seg.get("text", "")).strip()
        else:
            s_start = float(getattr(seg, "start", 0.0))
            s_end = float(getattr(seg, "end", 0.0))
            raw_text = str(getattr(seg, "text", "")).strip()

        if s_end >= clip_start and s_start <= clip_end and raw_text:
            rel_start = max(0.0, s_start - clip_start)
            rel_end = min(clip_end - clip_start, s_end - clip_start)
            duration = rel_end - rel_start

            if duration > 0.1:
                lines = split_text_into_short_lines(raw_text, max_words=5, max_chars=28)
                num_lines = len(lines)
                line_duration = duration / max(1, num_lines)

                for i, line in enumerate(lines):
                    sub_start = rel_start + (i * line_duration)
                    sub_end = rel_start + ((i + 1) * line_duration)
                    clip_chunks.append(SubtitleChunk(start=sub_start, end=sub_end, text=line))

    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,{fontsize},&H0000FFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    dialogue_lines = []
    for chunk in clip_chunks:
        start_str = format_ass_timestamp(chunk.start)
        end_str = format_ass_timestamp(chunk.end)
        display_text = chunk.text.upper() if uppercase else chunk.text
        dialogue_lines.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{display_text}")

    full_ass_content = ass_header + "\n".join(dialogue_lines) + "\n"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(full_ass_content)

    print(f"📝 Generated ASS subtitles ({len(clip_chunks)} lines): {output_path.name}")
    return output_path

def burn_subtitles_into_video(
    input_video: Path,
    subtitle_path: Path,
    output_video: Path
) -> Path:
    """
    Combines subtitle track with input video.
    Uses FFmpeg subtitle stream embedding ('mov_text') or video filter rasterization.
    
    Args:
        input_video: Source vertical 9:16 MP4 video
        subtitle_path: Path to SRT or ASS subtitle file
        output_video: Target path for output MP4 file
    """
    input_video = Path(input_video)
    subtitle_path = Path(subtitle_path)
    output_video = Path(output_video)
    output_video.parent.mkdir(parents=True, exist_ok=True)

    if not input_video.exists():
        raise SubtitleError(f"Input video file not found: '{input_video}'")
    if not subtitle_path.exists():
        raise SubtitleError(f"Subtitle file not found: '{subtitle_path}'")

    # If input subtitle is ASS, convert/ensure SRT is available for mov_text embedding
    srt_path = subtitle_path
    if subtitle_path.suffix.lower() == ".ass":
        srt_path = subtitle_path.with_suffix(".srt")

    # Handle clips without spoken speech (0-byte subtitle files)
    if subtitle_path.stat().st_size == 0 or (srt_path.exists() and srt_path.stat().st_size == 0):
        print(f"ℹ️ No speech subtitles in clip timeframe. Exporting clean video -> '{output_video.name}'...")
        import shutil
        shutil.copyfile(input_video, output_video)
        return output_video

    # Try FFmpeg video filter burn first if libass is available
    escaped_sub = escape_ffmpeg_path(subtitle_path)
    burn_cmd = [
        "ffmpeg", "-y",
        "-i", str(input_video),
        "-vf", f"ass='{escaped_sub}'",
        "-c:v", HW_ENCODER,
        "-b:v", "5M",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(output_video)
    ]

    try:
        res = subprocess.run(burn_cmd, capture_output=True, text=True, check=True)
        print(f"✅ Hard-burned ASS subtitles into video frame: {output_video.name}")
        return output_video
    except (subprocess.CalledProcessError, Exception):
        pass

    # Standard fallback: Embed MP4 mobile subtitle stream ('mov_text')
    print(f"💬 Embedding native MP4 mobile subtitle track into video -> '{output_video.name}'...")
    embed_cmd = [
        "ffmpeg", "-y",
        "-i", str(input_video),
        "-i", str(srt_path),
        "-c:v", "copy",
        "-c:a", "copy",
        "-c:s", "mov_text",
        "-movflags", "+faststart",
        str(output_video)
    ]

    try:
        subprocess.run(embed_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as err:
        raise SubtitleError(f"FFmpeg subtitle embedding failed: {err.stderr.decode('utf-8')}")

    print(f"✅ Subtitles embedded into MP4: {output_video.name}")
    return output_video
