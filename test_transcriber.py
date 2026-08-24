#!/usr/bin/env python3
"""
Test script for Local Speech Transcriber module.
Verifies data structures, timestamp formatting, JSON export, SRT export, and speech detection.
"""

import os
import json
import wave
import struct
import unittest
from pathlib import Path
from transcriber import (
    transcribe_audio,
    save_transcript_as_json,
    save_transcript_as_srt,
    format_timestamp_srt,
    TranscriptSegment,
    TranscriptionResult
)
import config

def create_synthetic_wav(filename: Path, duration_sec: float = 2.0):
    """Generates a short 16kHz mono WAV file for instant unit testing."""
    sample_rate = 16000
    num_samples = int(sample_rate * duration_sec)
    
    with wave.open(str(filename), 'w') as wav_file:
        wav_file.setnchannels(1)     # Mono
        wav_file.setsampwidth(2)    # 16-bit
        wav_file.setframerate(sample_rate)
        
        # Write silent / low-noise audio frames
        for _ in range(num_samples):
            data = struct.pack('<h', 0)
            wav_file.writeframesraw(data)

class TestTranscriber(unittest.TestCase):

    def test_srt_timestamp_formatting(self):
        """Test conversion of float seconds to SRT timecodes (HH:MM:SS,mmm)."""
        print("\n🧪 Testing SRT Timestamp Formatting...")
        self.assertEqual(format_timestamp_srt(0.0), "00:00:00,000")
        self.assertEqual(format_timestamp_srt(65.25), "00:01:05,250")
        self.assertEqual(format_timestamp_srt(3661.05), "01:01:01,050")
        print("  ✅ Timestamp formatting verified.")

    def test_json_and_srt_export(self):
        """Test saving TranscriptionResult to JSON and SRT files."""
        print("\n🧪 Testing JSON & SRT File Export...")
        sample_segments = [
            TranscriptSegment(id=0, start=0.0, end=3.5, text="Hello world! Welcome to Mac M1 local AI."),
            TranscriptSegment(id=1, start=3.8, end=7.2, text="This video is processed completely locally.")
        ]
        
        result = TranscriptionResult(
            audio_path="/tmp/test_audio.wav",
            language="en",
            language_probability=0.99,
            duration=7.2,
            has_speech=True,
            segments=sample_segments
        )

        json_file = config.TEMP_DIR / "test_transcript.json"
        srt_file = config.TEMP_DIR / "test_transcript.srt"

        # 1. Save JSON
        save_transcript_as_json(result, json_file)
        self.assertTrue(json_file.exists(), "JSON file should exist")
        
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertEqual(data["language"], "en")
            self.assertEqual(len(data["segments"]), 2)
        print("  ✅ JSON export verified.")

        # 2. Save SRT
        save_transcript_as_srt(result, srt_file)
        self.assertTrue(srt_file.exists(), "SRT file should exist")
        
        with open(srt_file, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("00:00:00,000 --> 00:00:03,500", content)
            self.assertIn("Hello world!", content)
        print("  ✅ SRT export verified.")

    def test_synthetic_audio_transcription(self):
        """Test transcribing a fast synthetic WAV file to verify speech detection and pipeline."""
        print("\n🧪 Testing Audio Transcription pipeline with faster-whisper...")
        sample_wav = config.TEMP_DIR / "unit_test_sample.wav"
        create_synthetic_wav(sample_wav, duration_sec=1.5)

        print(f"  🎙️ Transcribing 1.5s sample audio with 'tiny' model...")
        result = transcribe_audio(sample_wav, model_size="tiny")
        
        self.assertIsNotNone(result)
        self.assertTrue(isinstance(result.has_speech, bool))
        self.assertGreater(result.duration, 0)
        
        print(f"  ✅ Speech detection result: {result.has_speech}")
        print("  ✅ Fast audio transcription test complete.")

if __name__ == "__main__":
    unittest.main()
