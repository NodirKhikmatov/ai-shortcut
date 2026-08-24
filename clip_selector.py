"""
Local Clip Selector Module Entrypoint
Delegates to modules/clip_selector.py for modular reusability.
"""

from modules.clip_selector import (
    select_interesting_clips,
    validate_and_clean_clip,
    parse_llm_json_response,
    fallback_clip_selector,
    generate_social_bios,
    ClipItem,
    ClipSelectionResult,
    ClipSelectionError
)

__all__ = [
    "select_interesting_clips",
    "validate_and_clean_clip",
    "parse_llm_json_response",
    "fallback_clip_selector",
    "generate_social_bios",
    "ClipItem",
    "ClipSelectionResult",
    "ClipSelectionError"
]
