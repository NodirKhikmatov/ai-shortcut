"""
Local Speech Transcriber Module Entrypoint
Delegates to modules/transcriber.py for modular reusability.
"""

from modules.transcriber import (
    transcribe_audio,
    save_transcript_as_json,
    save_transcript_as_srt,
    generate_formatted_transcript_text,
    TranscriptSegment,
    TranscriptionResult,
    TranscriptionError,
    format_timestamp_srt
)

__all__ = [
    "transcribe_audio",
    "save_transcript_as_json",
    "save_transcript_as_srt",
    "generate_formatted_transcript_text",
    "TranscriptSegment",
    "TranscriptionResult",
    "TranscriptionError",
    "format_timestamp_srt"
]
