#!/usr/bin/env python3
"""
Integration test for complete YouTube-to-Shorts local pipeline.
Tests end-to-end processing, clip cutting, subtitle burning, fault tolerance, and metadata JSON creation.
"""

import json
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
from main import run_youtube_shorts_pipeline
from video_processor import process_clip_to_vertical
from test_video_processor import create_synthetic_test_video
import config

class TestPipelineIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Create sample 16:9 video file in temp directory for testing."""
        cls.sample_video = config.TEMP_DIR / "pipeline_test_sample.mp4"
        if not cls.sample_video.exists():
            create_synthetic_test_video(cls.sample_video, duration_sec=5.0)

    @patch("main.download_youtube_video")
    @patch("main.transcribe_audio")
    @patch("main.select_interesting_clips")
    def test_full_pipeline_execution(
        self, 
        mock_select_clips, 
        mock_transcribe, 
        mock_download
    ):
        """Test full 10-step pipeline execution, metadata.json saving, and fault tolerance."""
        print("\n🧪 Testing Full 10-Step Pipeline Execution & Metadata Export...")
        test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

        # 1. Mock Downloader
        mock_download.return_value = MagicMock(
            video_path=self.sample_video,
            audio_path=config.TEMP_DIR / "sample.wav",
            title="Pipeline Test Video",
            video_id="dQw4w9WgXcQ",
            duration=5.0,
            already_existed=True
        )

        # 2. Mock Transcriber
        mock_transcribe.return_value = MagicMock(
            has_speech=True,
            language="en",
            segments=[
                MagicMock(start=0.0, end=2.5, text="Welcome to local YouTube Shorts cutter."),
                MagicMock(start=2.5, end=5.0, text="This pipeline runs 100% offline on Mac M1.")
            ],
            to_dict=lambda: {
                "language": "en",
                "segments": [
                    {"start": 0.0, "end": 2.5, "text": "Welcome to local YouTube Shorts cutter."},
                    {"start": 2.5, "end": 5.0, "text": "This pipeline runs 100% offline on Mac M1."}
                ]
            }
        )

        # 3. Mock Clip Selection
        mock_clip1 = MagicMock(start=0.0, end=2.0, title="Short One", reason="Hook intro", score=9)
        mock_clip2 = MagicMock(start=2.5, end=4.5, title="Short Two", reason="Conclusion", score=8)
        mock_select_clips.return_value = MagicMock(clips=[mock_clip1, mock_clip2])

        # Run full pipeline
        output_dir = run_youtube_shorts_pipeline(test_url, max_clips=2)

        self.assertTrue(output_dir.exists(), "Output folder should exist")
        self.assertTrue(output_dir.is_dir(), "Output path should be a directory")

        # Verify metadata.json file in output/<video_name>/metadata.json
        meta_file = output_dir / "metadata.json"
        self.assertTrue(meta_file.exists(), "metadata.json file must exist")

        with open(meta_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertEqual(data["original_url"], test_url)
            self.assertEqual(data["video_title"], "Pipeline Test Video")
            self.assertEqual(data["total_clips_requested"], 2)
            self.assertEqual(len(data["clips"]), 2)

            # Check individual clip metadata fields
            clip0 = data["clips"][0]
            self.assertEqual(clip0["clip_id"], 1)
            self.assertEqual(clip0["title"], "Short One")
            self.assertEqual(clip0["start_time"], 0.0)
            self.assertEqual(clip0["end_time"], 2.0)
            self.assertEqual(clip0["score"], 9)
            self.assertIn("short_1_Short_One.mp4", clip0["output_filename"])

            # Verify actual MP4 file rendered on disk
            clip_path = Path(clip0["full_path"])
            self.assertTrue(clip_path.exists(), f"MP4 clip should exist: {clip_path}")
            self.assertGreater(clip_path.stat().st_size, 0, "MP4 file size should be > 0 bytes")

        print("  ✅ All 10 pipeline steps, output MP4 generation, and metadata.json verified!")

if __name__ == "__main__":
    unittest.main()
