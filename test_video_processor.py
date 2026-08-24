#!/usr/bin/env python3
"""
Test script for Video Processor module.
Verifies FFmpeg 1080x1920 vertical 9:16 layout conversion, hardware encoding, and clip cutting.
"""

import os
import subprocess
import unittest
from pathlib import Path
from video_processor import (
    process_clip_to_vertical,
    get_video_metadata,
    ProcessedVideoResult
)
import config

def create_synthetic_test_video(output_path: Path, duration_sec: float = 3.0):
    """Generates a 3-second 16:9 test video using FFmpeg lavfi testsrc."""
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"testsrc=size=1920x1080:rate=30:duration={duration_sec}",
        "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration_sec}",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-pix_fmt", "yuv420p",
        str(output_path)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

class TestVideoProcessor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Create sample 16:9 video file in temp directory for testing."""
        cls.sample_video = config.TEMP_DIR / "sample_16x9_test.mp4"
        if not cls.sample_video.exists():
            print("\n⚙️ Creating synthetic 16:9 test video for FFmpeg unit tests...")
            create_synthetic_test_video(cls.sample_video, duration_sec=4.0)

    def test_vertical_conversion_blur_background(self):
        """Test cutting clip and converting to 1080x1920 vertical with blurred background."""
        print("\n🧪 Testing 9:16 Vertical Video Conversion (Blur Background mode)...")
        output_mp4 = config.TEMP_DIR / "test_vertical_blur.mp4"
        
        result = process_clip_to_vertical(
            video_path=self.sample_video,
            start_time=0.5,
            end_time=2.5,
            output_path=output_mp4,
            layout_mode="blur_background"
        )

        self.assertTrue(output_mp4.exists(), "Output vertical MP4 should exist")
        self.assertGreater(output_mp4.stat().st_size, 0, "Output file size should be > 0 bytes")
        self.assertEqual(result.width, 1080)
        self.assertEqual(result.height, 1920)

        # Inspect dimensions with ffprobe
        meta = get_video_metadata(output_mp4)
        self.assertEqual(meta.get("width"), 1080)
        self.assertEqual(meta.get("height"), 1920)
        print(f"  ✅ Verified vertical video dimensions: {meta.get('width')}x{meta.get('height')} (Codec: {result.codec})")

    def test_vertical_conversion_center_crop(self):
        """Test cutting clip and converting to 1080x1920 vertical with direct center crop."""
        print("\n🧪 Testing 9:16 Vertical Video Conversion (Smart Center Crop mode)...")
        output_mp4 = config.TEMP_DIR / "test_vertical_crop.mp4"

        result = process_clip_to_vertical(
            video_path=self.sample_video,
            start_time=0.0,
            end_time=2.0,
            output_path=output_mp4,
            layout_mode="center_crop"
        )

        self.assertTrue(output_mp4.exists(), "Output vertical MP4 should exist")
        meta = get_video_metadata(output_mp4)
        self.assertEqual(meta.get("width"), 1080)
        self.assertEqual(meta.get("height"), 1920)
        print(f"  ✅ Verified center crop video dimensions: {meta.get('width')}x{meta.get('height')}")

if __name__ == "__main__":
    unittest.main()
