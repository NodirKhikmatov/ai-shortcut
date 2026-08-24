#!/usr/bin/env python3
"""
Test script for Automatic Subtitle Engine module.
Verifies line splitting, relative timestamp calculations, ASS/SRT subtitle generation, and FFmpeg subtitle processing.
"""

import os
import unittest
from pathlib import Path
from subtitle import (
    generate_clip_ass_subtitles,
    generate_clip_srt_subtitles,
    burn_subtitles_into_video,
    split_text_into_short_lines,
    format_ass_timestamp
)
import config

class TestSubtitleEngine(unittest.TestCase):

    def test_line_splitting(self):
        """Test breaking long text into punchy short lines for mobile viewports."""
        print("\n🧪 Testing Mobile Subtitle Line Splitting...")
        long_sentence = "This is a very long sentence that needs to be broken up into short readable mobile lines."
        lines = split_text_into_short_lines(long_sentence, max_words=4, max_chars=25)
        
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(len(line.split()), 4)
        print(f"  ✅ Split long sentence into {len(lines)} short lines: {lines}")

    def test_ass_timestamp_format(self):
        """Test formatting ASS timecodes (H:MM:SS.cs)."""
        print("\n🧪 Testing ASS Timestamp Formatting...")
        self.assertEqual(format_ass_timestamp(0.0), "0:00:00.00")
        self.assertEqual(format_ass_timestamp(65.25), "0:01:05.25")
        print("  ✅ ASS timestamp formatting verified.")

    def test_ass_and_srt_subtitle_generation(self):
        """Test ASS & SRT subtitle file creation with relative timestamp offsets."""
        print("\n🧪 Testing Relative Timestamp Subtitle Generation...")
        mock_transcript = {
            "segments": [
                {"start": 10.0, "end": 15.0, "text": "Welcome to local AI video processing."},
                {"start": 15.0, "end": 20.0, "text": "All subtitles are processed automatically."}
            ]
        }
        
        ass_output = config.TEMP_DIR / "unit_test_subs.ass"
        srt_output = config.TEMP_DIR / "unit_test_subs.srt"
        
        # Clip start at 10.0s -> relative timestamps start at 0.0s
        generate_clip_ass_subtitles(
            transcript_segments=mock_transcript,
            clip_start=10.0,
            clip_end=20.0,
            output_path=ass_output
        )

        generate_clip_srt_subtitles(
            transcript_segments=mock_transcript,
            clip_start=10.0,
            clip_end=20.0,
            output_path=srt_output
        )

        self.assertTrue(ass_output.exists(), "ASS file should exist")
        self.assertTrue(srt_output.exists(), "SRT file should exist")

        with open(srt_output, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("00:00:00,000 --> 00:00:02,500", content) # Relative start time
            self.assertIn("WELCOME TO LOCAL AI", content)

        print("  ✅ Relative timestamp ASS & SRT subtitles generated successfully.")

    def test_subtitle_burn_into_video(self):
        """Test combining subtitles into vertical 9:16 video via FFmpeg."""
        print("\n🧪 Testing FFmpeg Subtitle Processing into Vertical Video...")
        test_video = config.TEMP_DIR / "test_vertical_blur.mp4"
        srt_file = config.TEMP_DIR / "unit_test_subs.srt"
        output_burned = config.TEMP_DIR / "test_vertical_subtitled.mp4"

        if not test_video.exists() or not srt_file.exists():
            print("  ℹ️ Sample test video/srt file not present. Skipping burn test.")
            return

        result_path = burn_subtitles_into_video(test_video, srt_file, output_burned)
        self.assertTrue(result_path.exists(), "Subtitled video MP4 should exist")
        self.assertGreater(result_path.stat().st_size, 0, "Video size > 0 bytes")
        print(f"  ✅ Subtitles successfully integrated into vertical MP4: {result_path.name}")

if __name__ == "__main__":
    unittest.main()
