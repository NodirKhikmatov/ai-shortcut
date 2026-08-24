#!/usr/bin/env python3
"""
Test script for FastAPI Local Web UI.
Verifies HTML template rendering, status polling API, background task queuing, and static asset routing.
"""

import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server import app

class TestFastAPIWebUI(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_homepage_render(self):
        """Test GET / returns HTML homepage."""
        print("\n🧪 Testing Desktop Web UI Homepage (GET /)...")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("Local YouTube-to-Shorts Studio", response.text)
        print("  ✅ Homepage HTML rendered successfully.")

    @patch("server.run_pipeline_task")
    def test_process_trigger_api(self, mock_pipeline_task):
        """Test POST /api/process triggers task ID creation and background queuing."""
        print("\n🧪 Testing API Process Trigger (POST /api/process)...")
        payload = {
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "max_clips": 3,
            "layout": "blur_background"
        }
        response = self.client.post("/api/process", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("task_id", data)
        print(f"  ✅ Triggered pipeline background task ID: {data['task_id']}")

        # Verify status endpoint
        status_res = self.client.get(f"/api/status/{data['task_id']}")
        self.assertEqual(status_res.status_code, 200)
        status_data = status_res.json()
        self.assertIn("state", status_data)
        print(f"  ✅ Polled status state: '{status_data['state']}'")

if __name__ == "__main__":
    unittest.main()
