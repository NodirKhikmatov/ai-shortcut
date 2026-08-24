import os
import re
import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Union
import ollama

try:
    from config import OLLAMA_HOST, OLLAMA_MODEL, MIN_CLIP_DURATION, MAX_CLIP_DURATION, DEFAULT_MAX_CLIPS
except ImportError:
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    MIN_CLIP_DURATION = 35
    MAX_CLIP_DURATION = 90
    DEFAULT_MAX_CLIPS = 1

CS2_PRIORITY_PATTERNS = [
    r"\b1v5\b", r"\b1v4\b", r"\b1v3\b", r"\b1v2\b", r"\b1v1\b",
    r"\bclutch\b", r"\bace\b", r"\bquad kill\b", r"\bfour kills\b",
    r"\bthree kills\b", r"\btriple kill\b", r"\blast player\b",
    r"\bbomb planted\b", r"\bbomb defused\b", r"\bround win\b",
    r"\bmatch point\b", r"\bentry frag\b", r"\bheadshot\b", r"\b5k\b", r"\b4k\b"
]

def generate_social_bios(title: str, reason: str) -> dict:
    """Generates ready-to-copy rich descriptions and social captions for YouTube Shorts, Instagram Reels, and TikTok."""
    clean_title = title.strip()
    clean_reason = reason.strip()
    
    youtube_description = (
        f"📌 {clean_title.upper()}\n\n"
        f"🎬 CS2 Round Highlight:\n"
        f"{clean_reason}\n\n"
        f"💡 Round Highlights:\n"
        f"• Complete CS2 Gameplay Round\n"
        f"• High-skill clutch & frag moments\n\n"
        f"💬 What did you think of this play? Comment below!\n\n"
        f"🔔 Subscribe for more daily CS2 highlights & clutches!\n\n"
        f"--------------------------------------------------\n"
        f"#CS2 #CounterStrike2 #CSGO #CS2Highlights #Clutch #Ace #CS2Clutch #GamingShorts"
    )

    instagram_caption = (
        f"🔥 {clean_title} 💡\n\n"
        f"{clean_reason}\n\n"
        f"👇 Rate this play 1-10 in the comments! 💬\n"
        f"📌 Save for later\n"
        f"🚀 Share with your CS2 duo\n\n"
        f".\n.\n"
        f"#cs2 #counterstrike #csgohighlights #cs2clutch #esports #gamingreels #viral"
    )

    tiktok_caption = (
        f"{clean_title} 😱🔥 {clean_reason} #cs2 #counterstrike2 #clutch #csgo #fyp #foryou #viral #gaming"
    )

    return {
        "youtube": youtube_description,
        "instagram": instagram_caption,
        "tiktok": tiktok_caption
    }

@dataclass
class ClipItem:
    """
    Represents a selected CS2 short-form video round segment with detailed editor scores.
    """
    start: float              # Start timestamp in seconds
    end: float                # End timestamp in seconds
    title: str                # Catchy hook headline
    reason: str               # Explanation of why it's a highlight round
    score: float = 9.0        # Composite score 1.0-10.0
    event: str = "CS2 Highlight Round" # CS2 event type ("1v3 clutch", "ace", "multi kill", etc.)
    hook_strength: int = 9    # Legacy compatibility fields
    curiosity: int = 9
    emotional_impact: int = 9
    info_value: int = 9
    standalone_quality: int = 10

    def to_dict(self) -> dict:
        return {
            "start": round(self.start, 2),
            "end": round(self.end, 2),
            "title": self.title,
            "reason": self.reason,
            "score": round(float(self.score), 1),
            "event": self.event,
            "hook_strength": self.hook_strength,
            "curiosity": self.curiosity,
            "emotional_impact": self.emotional_impact,
            "info_value": self.info_value,
            "standalone_quality": self.standalone_quality,
            "bios": generate_social_bios(self.title, self.reason)
        }

@dataclass
class ClipSelectionResult:
    """
    Output container for clip selection module.
    """
    clips: list[ClipItem]
    model_used: str
    from_fallback: bool

    def to_dict(self) -> dict:
        return {
            "clips": [c.to_dict() for c in self.clips],
            "model_used": self.model_used,
            "from_fallback": self.from_fallback
        }

class ClipSelectionError(Exception):
    """Custom exception for clip selection failure."""
    pass

def parse_timestamp_to_seconds(ts: Union[str, int, float]) -> float:
    """Converts HH:MM:SS or MM:SS or float/int to seconds float."""
    if isinstance(ts, (int, float)):
        return float(ts)
    ts_str = str(ts).strip()
    parts = ts_str.split(':')
    try:
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        return float(ts_str)
    except (ValueError, TypeError):
        return 0.0

INTRO_BLACKLIST_PATTERNS = [
    r"\bwelcome back\b",
    r"\bhey guys\b",
    r"\bin today'?s video\b",
    r"\blike and subscribe\b",
    r"\bhit the bell\b",
    r"\bmy name is\b",
    r"\bthanks for watching\b",
    r"\bsee you in the next\b"
]

def validate_and_clean_clip(
    item: dict, 
    min_dur: float = 15.0, 
    max_dur: float = 130.0
) -> Optional[ClipItem]:
    """
    Validates a CS2 clip raw dictionary from LLM output.
    Ensures start < end, duration is within bounds (15s to 130s for complete rounds), and required fields exist.
    """
    if not isinstance(item, dict):
        return None

    raw_start = item.get("start") if "start" in item else item.get("start_time", 0.0)
    raw_end = item.get("end") if "end" in item else item.get("end_time", 0.0)
    
    start_sec = parse_timestamp_to_seconds(raw_start)
    end_sec = parse_timestamp_to_seconds(raw_end)
    duration = end_sec - start_sec

    # Allow complete CS2 rounds (15s to 130s)
    if start_sec >= end_sec or duration < 10.0 or duration > 130.0:
        return None

    title = str(item.get("title", "INSANE CS2 ROUND")).strip()
    reason = str(item.get("reason", "Highlight CS2 gameplay round")).strip()
    event = str(item.get("event", "CS2 Highlight Round")).strip()
    
    def safe_score(key: str, default: float = 9.0) -> float:
        try:
            val = float(item.get(key, default))
            return max(1.0, min(10.0, val))
        except (ValueError, TypeError):
            return default

    score = safe_score("score", safe_score("viral_score", 9.0))
    hook_strength = int(safe_score("hook_strength", score))
    curiosity = int(safe_score("curiosity", score))
    emotional_impact = int(safe_score("emotional_impact", score))
    info_value = int(safe_score("info_value", score))
    standalone_quality = int(safe_score("standalone_quality", score))

    return ClipItem(
        start=round(start_sec, 2),
        end=round(end_sec, 2),
        title=title if title else "INSANE CS2 ROUND",
        reason=reason if reason else "Highlight CS2 gameplay round",
        score=round(score, 1),
        event=event if event else "CS2 Highlight Round",
        hook_strength=hook_strength,
        curiosity=curiosity,
        emotional_impact=emotional_impact,
        info_value=info_value,
        standalone_quality=standalone_quality
    )

def parse_llm_json_response(response_text: str) -> list[dict]:
    """
    Robust JSON parser for LLM responses.
    Handles single dict {"start": ...}, {"clips": [...]}, or list [{...}].
    """
    if not response_text:
        return []

    cleaned_text = response_text.strip()
    
    if "```" in cleaned_text:
        match = re.search(r'```(?:json)?\s*(.*?)\s*```', cleaned_text, re.DOTALL)
        if match:
            cleaned_text = match.group(1).strip()

    try:
        data = json.loads(cleaned_text)
        if isinstance(data, dict):
            if "clips" in data and isinstance(data["clips"], list):
                return data["clips"]
            elif "start" in data and "end" in data:
                return [data]
        elif isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass

    # Regex search for single dict: { "start": 123.4, "end": 187.8, ... }
    dict_match = re.search(r'\{\s*"start"\s*:.*?"end"\s*:.*?\}', cleaned_text, re.DOTALL)
    if dict_match:
        try:
            data = json.loads(dict_match.group(0))
            if isinstance(data, dict):
                return [data]
        except json.JSONDecodeError:
            pass

    # Regex search for {"clips": [...]}
    clips_match = re.search(r'\{\s*"clips"\s*:\s*\[.*?\]\s*\}', cleaned_text, re.DOTALL)
    if clips_match:
        try:
            data = json.loads(clips_match.group(0))
            if "clips" in data and isinstance(data["clips"], list):
                return data["clips"]
        except json.JSONDecodeError:
            pass

    # Regex search for list [...]
    array_match = re.search(r'\[\s*\{.*?\}\s*\]', cleaned_text, re.DOTALL)
    if array_match:
        try:
            data = json.loads(array_match.group(0))
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

    return []

def format_transcript_for_prompt(transcript_data: Union[dict, list]) -> str:
    """Formats transcript JSON dict or segment list into structured timecoded string."""
    segments = []
    if isinstance(transcript_data, dict) and "segments" in transcript_data:
        segments = transcript_data["segments"]
    elif isinstance(transcript_data, list):
        segments = transcript_data
    
    lines = []
    for seg in segments:
        if isinstance(seg, dict):
            s_sec = float(seg.get("start", 0.0))
            e_sec = float(seg.get("end", 0.0))
            txt = seg.get("text", "").strip()
        else:
            s_sec = float(getattr(seg, "start", 0.0))
            e_sec = float(getattr(seg, "end", 0.0))
            txt = getattr(seg, "text", "").strip()

        hrs_s = int(s_sec // 3600)
        mins_s = int((s_sec % 3600) // 60)
        secs_s = int(s_sec % 60)
        start_str = f"{hrs_s:02d}:{mins_s:02d}:{secs_s:02d}" if hrs_s > 0 else f"{mins_s:02d}:{secs_s:02d}"

        hrs_e = int(e_sec // 3600)
        mins_e = int((e_sec % 3600) // 60)
        secs_e = int(e_sec % 60)
        end_str = f"{hrs_e:02d}:{mins_e:02d}:{secs_e:02d}" if hrs_e > 0 else f"{mins_e:02d}:{secs_e:02d}"

        lines.append(f"[{start_str} - {end_str}] ({s_sec:.1f}s - {e_sec:.1f}s) {txt}")
        
    return "\n".join(lines)

def select_interesting_clips(
    transcript_input: Union[dict, list],
    model_name: Optional[str] = None,
    max_clips: int = 1
) -> ClipSelectionResult:
    """
    Analyzes transcript using local Ollama (Qwen) specifically as a CS2 esports round selector.
    Selects EXACTLY ONE complete, highlight-worthy CS2 round.
    """
    selected_model = model_name or os.getenv("OLLAMA_MODEL", OLLAMA_MODEL)
    formatted_transcript = format_transcript_for_prompt(transcript_input)

    if not formatted_transcript.strip():
        return ClipSelectionResult(clips=[], model_used=selected_model, from_fallback=True)

    system_prompt = (
        "You are an expert Counter-Strike 2 (CS2) esports analyst and viral highlight editor. "
        "Your goal is to identify ONE complete, highly exciting CS2 round from transcript timecodes.\n\n"
        "SELECTION PRIORITIES (in order of priority):\n"
        "1. Most exciting round\n"
        "2. Clutch situations (1vX situations: 1v1, 1v2, 1v3, 1v4, 1v5)\n"
        "3. Multi-kills (3k, 4k, quad kill)\n"
        "4. Ace (5k)\n"
        "5. Important opening kills or entry frags\n"
        "6. Comebacks or match point round-winning moments\n"
        "7. Crazy aim/skill moments, ninja defuses, or unexpected plays\n\n"
        "CRITICAL RULES FOR CS2 ROUND SELECTION:\n"
        "- Select EXACTLY ONE COMPLETE CS2 ROUND from the transcript.\n"
        "- Do NOT select an arbitrary 30-60 second section. Do NOT cut in the middle of a round.\n"
        "- The clip should start shortly BEFORE the round begins (prep/buy phase) and end shortly AFTER the round ends (round victory/defuse/explosion).\n"
        "- Preferred duration is 35-90 seconds. If a very exciting round lasts longer than 90 seconds (up to 120s), ALLOW IT! A complete interesting round is more important than exact duration.\n"
        "- Give high priority if transcript contains: '1v3', '1v2', '1v4', '1v5', 'clutch', 'ace', 'quad kill', 'three kills', 'last player', 'bomb planted', 'bomb defused', 'round win', 'match point'.\n"
        "- Do NOT invent timestamps. Use ONLY timestamps available in the transcript.\n"
        "- If the transcript does not contain enough information to confidently identify a complete CS2 round, choose the strongest identifiable gameplay segment and explain why in the reason field."
    )

    user_prompt = f"""
Select EXACTLY ONE complete CS2 round that is the most highlight-worthy round in the video.

Respond ONLY with valid JSON matching this exact schema:

{{
  "start": 123.4,
  "end": 187.8,
  "title": "INSANE 1v3 CLUTCH",
  "score": 9.7,
  "event": "1v3 clutch",
  "reason": "The player wins a difficult 1v3 clutch and closes the round."
}}

Do not return markdown. Do not return multiple clips. Do not invent timestamps. Use only timestamps available in the transcript.

Transcript:
{formatted_transcript}
"""

    print(f"🎯 Querying local Ollama model '{selected_model}' (CS2 Highlight Round Selector)...")

    try:
        client = ollama.Client(host=OLLAMA_HOST)
        response = client.chat(
            model=selected_model,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}
            ],
            format='json',
            options={'temperature': 0.2},
            keep_alive='0s'
        )

        content = response['message']['content']
        print(f"📋 Raw LLM response:\n{content[:500]}")
        raw_items = parse_llm_json_response(content)
        print(f"📋 Parsed {len(raw_items)} raw items from LLM response")

        valid_clips = []
        for i, raw_item in enumerate(raw_items):
            print(f"📋 Raw item {i}: start={raw_item.get('start')}, end={raw_item.get('end')}, title={raw_item.get('title', 'N/A')}")
            clip = validate_and_clean_clip(raw_item, MIN_CLIP_DURATION, 130.0)
            if clip:
                valid_clips.append(clip)
                print(f"  ✅ Valid clip: [{clip.start}s - {clip.end}s] duration={clip.end - clip.start:.1f}s")
            else:
                # Debug: explain why validation failed
                raw_start = raw_item.get("start", raw_item.get("start_time", "MISSING"))
                raw_end = raw_item.get("end", raw_item.get("end_time", "MISSING"))
                try:
                    s = parse_timestamp_to_seconds(raw_start)
                    e = parse_timestamp_to_seconds(raw_end)
                    dur = e - s
                    print(f"  ❌ Rejected: start={s}, end={e}, duration={dur:.1f}s (need 10-130s, start<end)")
                except Exception:
                    print(f"  ❌ Rejected: could not parse start={raw_start}, end={raw_end}")

        if valid_clips:
            valid_clips.sort(key=lambda c: c.score, reverse=True)
            best_clip = valid_clips[0]
            print(f"✨ Ollama ({selected_model}) selected CS2 highlight round: '{best_clip.title}' [{best_clip.start}s - {best_clip.end}s] ({best_clip.event})")
            return ClipSelectionResult(
                clips=[best_clip],
                model_used=selected_model,
                from_fallback=False
            )
        else:
            print("⚠️ LLM output contained no valid CS2 round. Using CS2 heuristic fallback...")

    except Exception as e:
        print(f"⚠️ Ollama query notice ({e}). Using CS2 heuristic fallback...")

    fallback_clips = fallback_clip_selector(transcript_input, max_clips=max_clips)
    return ClipSelectionResult(
        clips=fallback_clips,
        model_used="heuristic_cs2_fallback",
        from_fallback=True
    )

def fallback_clip_selector(
    transcript_input: Union[dict, list], 
    max_clips: int = 1
) -> list[ClipItem]:
    """
    CS2 Fallback heuristic algorithm.
    Scans transcript for CS2 round keywords (clutch, ace, 1v3, bomb planted, etc.) and selects EXACTLY ONE complete round.
    """
    segments = []
    if isinstance(transcript_input, dict) and "segments" in transcript_input:
        segments = transcript_input["segments"]
    elif isinstance(transcript_input, list):
        segments = transcript_input

    if not segments:
        return []

    def get_seg_start(s):
        return float(s.get("start", 0.0)) if isinstance(s, dict) else float(getattr(s, "start", 0.0))
    
    def get_seg_end(s):
        return float(s.get("end", 0.0)) if isinstance(s, dict) else float(getattr(s, "end", 0.0))

    def get_seg_text(s):
        return str(s.get("text", "") if isinstance(s, dict) else getattr(s, "text", "")).strip()

    total_duration = get_seg_end(segments[-1])

    if total_duration <= 90.0:
        return [
            ClipItem(
                start=get_seg_start(segments[0]),
                end=round(total_duration, 2),
                title="INSANE CS2 ROUND",
                reason="Full CS2 gameplay round highlight",
                score=9.5,
                event="CS2 Round Highlight"
            )
        ]

    # Filter out intro segments (skip intro greetings in first 60 seconds)
    start_index = 0
    for idx, s in enumerate(segments):
        if get_seg_start(s) > 60.0:
            break
        text_lower = get_seg_text(s).lower()
        if any(re.search(pat, text_lower) for pat in INTRO_BLACKLIST_PATTERNS):
            start_index = idx + 1

    if start_index >= len(segments):
        start_index = 0

    target_window = 60.0
    candidate_clips = []

    for idx in range(start_index, len(segments)):
        s = segments[idx]
        c_start = get_seg_start(s)
        c_end = c_start + target_window
        
        end_idx = idx
        while end_idx < len(segments) and get_seg_end(segments[end_idx]) < c_end:
            end_idx += 1
        
        if end_idx >= len(segments):
            end_idx = len(segments) - 1

        actual_duration = get_seg_end(segments[end_idx]) - c_start
        if actual_duration < 20.0:
            continue

        # Evaluate CS2 keywords in window
        window_text = " ".join(get_seg_text(segments[i]) for i in range(idx, end_idx + 1)).lower()
        score = 5.0
        detected_event = "CS2 Round Highlight"

        if re.search(r"\b1v3\b|\b1v4\b|\b1v5\b", window_text):
            score += 4.5
            detected_event = "Insane Clutch 1vX"
        elif re.search(r"\bace\b|\b5k\b", window_text):
            score += 4.0
            detected_event = "Ace Round 5k"
        elif re.search(r"\b1v2\b|\b1v1\b|\bclutch\b", window_text):
            score += 3.5
            detected_event = "Clutch Round"
        elif re.search(r"\bquad kill\b|\b4k\b|\bfour kills\b", window_text):
            score += 3.0
            detected_event = "Multi-kill Round 4K"
        elif re.search(r"\bbomb planted\b|\bbomb defused\b|\bmatch point\b", window_text):
            score += 2.5
            detected_event = "Crucial Round Finish"

        # Also add words density score
        word_count = len(window_text.split())
        score += min(2.0, word_count / 100.0)

        candidate_clips.append({
            "start_idx": idx,
            "end_idx": end_idx,
            "start_t": c_start,
            "end_t": get_seg_end(segments[end_idx]),
            "score": score,
            "event": detected_event
        })

    # Sort by score descending, pick top N non-overlapping clips
    candidate_clips.sort(key=lambda c: c["score"], reverse=True)
    selected = []
    for cand in candidate_clips:
        # Check overlap with already selected clips
        overlaps = False
        for sel in selected:
            if not (cand["end_t"] <= sel["start_t"] or cand["start_t"] >= sel["end_t"]):
                overlaps = True
                break
        if not overlaps:
            selected.append(cand)
        if len(selected) >= max_clips:
            break

    result_clips = []
    for i, cand in enumerate(selected, 1):
        result_clips.append(
            ClipItem(
                start=round(cand["start_t"], 2),
                end=round(cand["end_t"], 2),
                title=f"CS2 HIGHLIGHT #{i} - {cand['event'].upper()}",
                reason=f"Highlight CS2 round featuring {cand['event']} gameplay moment.",
                score=min(10.0, round(cand["score"], 1)),
                event=cand["event"]
            )
        )

    # If no candidates found, return first 60s as fallback
    if not result_clips:
        result_clips.append(
            ClipItem(
                start=get_seg_start(segments[start_index]),
                end=get_seg_end(segments[min(start_index + 10, len(segments) - 1)]),
                title="CS2 HIGHLIGHT #1 - GAMEPLAY",
                reason="Best available CS2 gameplay segment.",
                score=7.0,
                event="CS2 Gameplay"
            )
        )

    return result_clips
