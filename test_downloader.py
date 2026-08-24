#!/usr/bin/env python3
"""
Test script for YouTube Downloader module.
Verifies URL validation, metadata fetching, local file caching, and error handling.
"""

import sys
import unittest
from pathlib import Path
from downloader import (
    download_youtube_video,
    validate_youtube_url,
    get_video_info,
    YouTubeDownloadError
)
import config

class TestYouTubeDownloader(unittest.TestCase):

    def test_url_validation(self):
        """Test URL validation helper."""
        print("\n🧪 Testing URL Validation...")
        valid_urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "http://www.youtube.com/watch?v=dQw4w9WgXcQ&feature=featured"
        ]
        invalid_urls = [
            "not_a_url",
            "https://google.com",
            "",
            None
        ]

        for url in valid_urls:
            self.assertTrue(validate_youtube_url(url), f"Should be valid: {url}")
            print(f"  ✅ Valid URL recognized: {url}")

        for url in invalid_urls:
            self.assertFalse(validate_youtube_url(url), f"Should be invalid: {url}")
            print(f"  ✅ Invalid URL rejected: {url}")

    def test_invalid_url_error_handling(self):
        """Test error handling on invalid or non-existent YouTube URLs."""
        print("\n🧪 Testing Error Handling for Invalid URLs...")
        invalid_url = "https://www.youtube.com/watch?v=invalid_id_999999999999"
        
        with self.assertRaises(YouTubeDownloadError):
            get_video_info(invalid_url)
        print("  ✅ Successfully caught YouTubeDownloadError for non-existent video.")

    def test_download_and_caching(self):
        """
        Test downloading a short sample public domain video and verifying cache skip behavior.
        Uses a short 10-second test video.
        """
        print("\n🧪 Testing Sample Video Download & Caching Logic...")
        test_url = "https://www.youtube.com/watch?v=aqz-KE-bpKQ" # Short sample video

        # First run: Downloads video (clean up existing test files first)
        for p in config.TEMP_DIR.glob("*aqz-KE-bpKQ*"):
            try:
                p.unlink()
            except Exception:
                pass

        print("  📥 Execution 1: Initial Download...")
        result1 = download_youtube_video(test_url, output_dir=config.TEMP_DIR)
        
        self.assertTrue(result1.video_path.exists(), "Video file should exist on disk")
        self.assertTrue(result1.audio_path.exists(), "Audio file should exist on disk")
        self.assertFalse(result1.already_existed, "First download should mark already_existed=False")
        print(f"  ✅ Downloaded successfully: {result1.title} ({result1.duration:.1f}s)")

        # Second run: Should skip download using cache
        print("  ⚡ Execution 2: Cached Download Check...")
        result2 = download_youtube_video(test_url, output_dir=config.TEMP_DIR)

        self.assertTrue(result2.already_existed, "Second download should skip and mark already_existed=True")
        self.assertEqual(result1.video_path, result2.video_path, "Paths should match cached files")
        print("  ✅ Re-download prevented! Cached files reused successfully.")

if __name__ == "__main__":
    unittest.main()
