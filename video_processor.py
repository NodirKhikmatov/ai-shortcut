"""
Local Video Processor Module Entrypoint
Delegates to modules/video_processor.py for modular reusability.
"""

from modules.video_processor import (
    process_clip_to_vertical,
    build_vertical_filter_graph,
    get_video_metadata,
    escape_ffmpeg_path,
    ProcessedVideoResult,
    VideoProcessingError
)

__all__ = [
    "process_clip_to_vertical",
    "build_vertical_filter_graph",
    "get_video_metadata",
    "escape_ffmpeg_path",
    "ProcessedVideoResult",
    "VideoProcessingError"
]
