"""
Local Subtitle Engine Module Entrypoint
Delegates to modules/subtitle_builder.py for modular reusability.
"""

from modules.subtitle_builder import (
    generate_clip_ass_subtitles,
    generate_clip_srt_subtitles,
    burn_subtitles_into_video,
    split_text_into_short_lines,
    format_ass_timestamp,
    format_srt_timestamp,
    SubtitleChunk,
    SubtitleError
)

__all__ = [
    "generate_clip_ass_subtitles",
    "generate_clip_srt_subtitles",
    "burn_subtitles_into_video",
    "split_text_into_short_lines",
    "format_ass_timestamp",
    "format_srt_timestamp",
    "SubtitleChunk",
    "SubtitleError"
]
