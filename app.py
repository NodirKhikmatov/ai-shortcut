#!/usr/bin/env python3
"""
Local YouTube-to-Shorts Web Application Runner
Launches FastAPI web server locally on Mac M1.
"""

import uvicorn
from server import app

if __name__ == "__main__":
    print("🚀 Starting Local YouTube-to-Shorts Web Studio...")
    print("🌐 Open http://127.0.0.1:8000 in your browser.")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
