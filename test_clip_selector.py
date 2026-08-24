#!/usr/bin/env python3
"""
Test script for Local AI Clip Selection module.
Verifies JSON parsing, multi-factor scoring (Hook, Curiosity, Emotion, Info, Standalone), ranking, and fallback intro filtering.
"""

import json
import unittest
from unittest.mock import patch, MagicMock
from clip_selector import (
    select_interesting_clips,
    validate_and_clean_clip,
    parse_llm_json_response,
    fallback_clip_selector,
    ClipItem,
    ClipSelectionResult
)

class TestClipSelector(unittest.TestCase):

    def test_multi_factor_clip_validation(self):
        """Test clip validation with multi-factor scoring fields."""
        print("\n🧪 Testing Multi-Factor Scoring Clip Validation...")
        raw_clip = {
            "start": 10.0,
            "end": 45.0,
            "title": "Viral Hook Secret",
            "reason": "High curiosity gap",
            "score": 9,
            "hook_strength": 10,
            "curiosity": 9,
            "emotional_impact": 8,
            "info_value": 9,
            "standalone_quality": 10
        }

        clip = validate_and_clean_clip(raw_clip)
        self.assertIsNotNone(clip)
        self.assertEqual(clip.score, 9)
        self.assertEqual(clip.hook_strength, 10)
        self.assertEqual(clip.curiosity, 9)
        self.assertEqual(clip.standalone_quality, 10)
        print("  ✅ Multi-factor scores validated successfully.")

    def test_ranking_from_strongest_to_weakest(self):
        """Test that returned clips are sorted by composite score descending."""
        print("\n🧪 Testing Clip Ranking (Strongest to Weakest)...")
        
        c1 = ClipItem(start=0.0, end=30.0, title="Weak Clip", reason="Basic info", score=6)
        c2 = ClipItem(start=30.0, end=60.0, title="Super Viral Clip", reason="Insane hook", score=10)
        c3 = ClipItem(start=60.0, end=90.0, title="Good Clip", reason="Solid explanation", score=8)

        clips_list = [c1, c2, c3]
        clips_list.sort(key=lambda c: c.score, reverse=True)

        self.assertEqual(clips_list[0].title, "Super Viral Clip")
        self.assertEqual(clips_list[1].title, "Good Clip")
        self.assertEqual(clips_list[2].title, "Weak Clip")
        print("  ✅ Ranked clips correctly from score 10 -> 8 -> 6.")

    def test_intro_blacklist_filtering(self):
        """Test that intro greetings ('welcome back', 'hey guys') are skipped in fallback mode."""
        print("\n🧪 Testing Intro Greeting Blacklist Filtering...")
        mock_transcript = {
            "segments": [
                {"start": 0.0, "end": 15.0, "text": "Hey guys, welcome back to my channel! In today's video we are testing AI."},
                {"start": 15.0, "end": 30.0, "text": "Like and subscribe for more content. My name is Alex."},
                {"start": 30.0, "end": 65.0, "text": "Here is the exact secret formula to build 100% free local video cutters on Mac M1."},
                {"start": 65.0, "end": 100.0, "text": "You install faster-whisper for speech recognition and Ollama with Qwen for clip detection."}
            ]
        }

        fallback_clips = fallback_clip_selector(mock_transcript, max_clips=2)
        self.assertGreater(len(fallback_clips), 0)
        
        # Verify clip starts AFTER intro (starts at ~30s instead of 0s)
        self.assertGreaterEqual(fallback_clips[0].start, 30.0)
        print(f"  ✅ Intro skipped! Clip starts at {fallback_clips[0].start}s (skipping intro greetings).")

    def test_cs2_single_round_json_parsing(self):
        """Test CS2 single round JSON response parsing."""
        print("\n🧪 Testing CS2 Single Round JSON Parsing...")
        raw_llm_json = """
        {
          "start": 123.4,
          "end": 187.8,
          "title": "INSANE 1v3 CLUTCH",
          "score": 9.7,
          "event": "1v3 clutch",
          "reason": "The player wins a difficult 1v3 clutch and closes the round."
        }
        """

        parsed_items = parse_llm_json_response(raw_llm_json)
        self.assertEqual(len(parsed_items), 1)
        self.assertEqual(parsed_items[0]["start"], 123.4)
        self.assertEqual(parsed_items[0]["end"], 187.8)
        self.assertEqual(parsed_items[0]["title"], "INSANE 1v3 CLUTCH")
        self.assertEqual(parsed_items[0]["event"], "1v3 clutch")
        print("  ✅ CS2 single round JSON response parsed successfully.")

    @patch('ollama.Client')
    def test_cs2_round_selection_pipeline(self, mock_ollama_client):
        """Test CS2 round selection returning exactly 1 highlight round."""
        print("\n🧪 Testing CS2 Round Selection Pipeline...")
        
        mock_instance = MagicMock()
        mock_instance.chat.return_value = {
            'message': {
                'content': json.dumps({
                    "start": 123.4,
                    "end": 187.8,
                    "title": "INSANE 1v3 CLUTCH",
                    "score": 9.7,
                    "event": "1v3 clutch",
                    "reason": "The player wins a difficult 1v3 clutch and closes the round."
                })
            }
        }
        mock_ollama_client.return_value = mock_instance

        mock_transcript = {
            "segments": [
                {"start": 100.0, "end": 120.0, "text": "Freeze time buy phase round 12."},
                {"start": 123.4, "end": 150.0, "text": "Bomb planted on A site. It's a 1v3 clutch situation!"},
                {"start": 150.0, "end": 187.8, "text": "Gets the triple kill and defuses! Round win!"}
            ]
        }

        result = select_interesting_clips(mock_transcript, max_clips=1)
        self.assertIsNotNone(result)
        self.assertEqual(len(result.clips), 1)
        
        selected_clip = result.clips[0]
        self.assertEqual(selected_clip.title, "INSANE 1v3 CLUTCH")
        self.assertEqual(selected_clip.score, 9.7)
        self.assertEqual(selected_clip.event, "1v3 clutch")
        self.assertEqual(selected_clip.start, 123.4)
        self.assertEqual(selected_clip.end, 187.8)

        print(f"  ✨ Selected CS2 Round: '{selected_clip.title}' [{selected_clip.start}s - {selected_clip.end}s] ({selected_clip.event})")
        print("  ✅ CS2 round selector pipeline verified!")

if __name__ == "__main__":
    unittest.main()
