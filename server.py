import os
import sys
import uuid
import json
import threading
from pathlib import Path
from typing import Dict, Any, Optional

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from pydantic import BaseModel

import config
from downloader import download_youtube_video, validate_youtube_url, sanitize_filename
from transcriber import transcribe_audio, save_transcript_as_json, save_transcript_as_srt
from clip_selector import select_interesting_clips, ClipSelectionResult, generate_social_bios
from subtitle import generate_clip_ass_subtitles, generate_clip_srt_subtitles, burn_subtitles_into_video
from video_processor import process_clip_to_vertical

app = FastAPI(title="Local YouTube-to-Shorts Studio (Mac M1)")

# Mount static assets and templates
BASE_DIR = Path(__file__).parent.resolve()
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Global task state tracker
tasks_status: Dict[str, Dict[str, Any]] = {}

class ProcessRequest(BaseModel):
    url: str
    max_clips: int = 1
    layout: str = "blur_background"
    whisper_model: str = "base"

@app.get("/", response_class=HTMLResponse)
async def serve_index(request: Request):
    """Serves the main desktop web application template."""
    return templates.TemplateResponse(request=request, name="index.html")

def run_pipeline_task(task_id: str, url: str, max_clips: int, layout: str, whisper_model: str = "base"):
    """Background task running the 10-step local pipeline."""
    try:
        # Step 1
        tasks_status[task_id] = {"state": "running", "percent": 5, "stage": "Step 1/10: Validating URL..."}
        if not validate_youtube_url(url):
            tasks_status[task_id] = {"state": "failed", "error": "Invalid YouTube URL"}
            return

        # Step 2
        tasks_status[task_id] = {"state": "running", "percent": 15, "stage": "Step 2/10: Downloading Video & Audio (yt-dlp)..."}
        download_res = download_youtube_video(url)
        
        video_title = download_res.title
        sanitized_folder = sanitize_filename(video_title)
        video_output_dir = config.OUTPUT_DIR / sanitized_folder
        video_output_dir.mkdir(parents=True, exist_ok=True)

        # Step 3 & 4 — with real-time sub-progress callback
        tasks_status[task_id] = {"state": "running", "percent": 35, "stage": f"Steps 3 & 4/10: Speech Recognition (Whisper '{whisper_model}')..."}

        def whisper_progress(pct, msg):
            tasks_status[task_id] = {"state": "running", "percent": pct, "stage": f"Steps 3 & 4/10: {msg}"}

        transcription_res = transcribe_audio(download_res.audio_path, model_size=whisper_model, progress_callback=whisper_progress)

        json_transcript_path = config.TEMP_DIR / f"{sanitized_folder}_transcript.json"
        srt_transcript_path = config.TEMP_DIR / f"{sanitized_folder}_transcript.srt"
        save_transcript_as_json(transcription_res, json_transcript_path)
        save_transcript_as_srt(transcription_res, srt_transcript_path)

        # Step 5 & 6
        tasks_status[task_id] = {"state": "running", "percent": 55, "stage": f"Steps 5 & 6/10: Viral Clip Detection (Ollama {config.OLLAMA_MODEL})..."}
        selection_res: ClipSelectionResult = select_interesting_clips(
            transcription_res.to_dict(),
            model_name=config.OLLAMA_MODEL,
            max_clips=max_clips
        )

        clips_to_process = selection_res.clips
        if not clips_to_process:
            tasks_status[task_id] = {"state": "failed", "error": "No clips selected from transcript"}
            return

        # Step 7-10
        total_clips = len(clips_to_process)
        metadata_clips = []
        successful = 0

        for idx, clip in enumerate(clips_to_process, start=1):
            pct = 60 + int((idx / total_clips) * 35)
            tasks_status[task_id] = {
                "state": "running", 
                "percent": pct, 
                "stage": f"Steps 7-10/10: Rendering Short #{idx}/{total_clips} ('{clip.title}')..."
            }

            clip_title_sanitized = sanitize_filename(clip.title)
            out_filename = f"short_{idx}_{clip_title_sanitized}.mp4"
            raw_cut_path = config.TEMP_DIR / f"{sanitized_folder}_raw_short_{idx}.mp4"
            sub_ass_path = config.TEMP_DIR / f"{sanitized_folder}_sub_{idx}.ass"
            sub_srt_path = config.TEMP_DIR / f"{sanitized_folder}_sub_{idx}.srt"
            final_mp4_path = video_output_dir / out_filename

            try:
                process_clip_to_vertical(
                    video_path=download_res.video_path,
                    start_time=clip.start,
                    end_time=clip.end,
                    output_path=raw_cut_path,
                    layout_mode=layout
                )

                generate_clip_ass_subtitles(
                    transcript_segments=transcription_res.to_dict(),
                    clip_start=clip.start,
                    clip_end=clip.end,
                    output_path=sub_ass_path
                )
                generate_clip_srt_subtitles(
                    transcript_segments=transcription_res.to_dict(),
                    clip_start=clip.start,
                    clip_end=clip.end,
                    output_path=sub_srt_path
                )

                burn_subtitles_into_video(
                    input_video=raw_cut_path,
                    subtitle_path=sub_ass_path if sub_ass_path.exists() else sub_srt_path,
                    output_video=final_mp4_path
                )

                successful += 1
                metadata_clips.append({
                    "clip_id": idx,
                    "title": clip.title,
                    "start_time": clip.start,
                    "end_time": clip.end,
                    "duration": round(clip.end - clip.start, 2),
                    "score": clip.score,
                    "reason": clip.reason,
                    "output_filename": out_filename,
                    "full_path": str(final_mp4_path.resolve()),
                    "bios": generate_social_bios(str(clip.title), str(clip.reason))
                })
            except Exception as clip_err:
                print(f"⚠️ Clip #{idx} error: {clip_err}")

        # Save metadata.json
        metadata_json_path = video_output_dir / "metadata.json"
        metadata_content = {
            "original_url": url,
            "video_title": video_title,
            "folder_name": sanitized_folder,
            "total_clips": len(metadata_clips),
            "clips": metadata_clips
        }

        with open(metadata_json_path, "w", encoding="utf-8") as f:
            json.dump(metadata_content, f, indent=2, ensure_ascii=False)

        tasks_status[task_id] = {
            "state": "completed",
            "percent": 100,
            "stage": "🎉 Pipeline Completed!",
            "result": metadata_content
        }

    except Exception as e:
        tasks_status[task_id] = {"state": "failed", "error": str(e)}

@app.post("/api/process")
async def start_pipeline_api(req: ProcessRequest, background_tasks: BackgroundTasks):
    """API endpoint to trigger background pipeline processing."""
    task_id = str(uuid.uuid4())
    tasks_status[task_id] = {"state": "queued", "percent": 0, "stage": "Initializing..."}
    
    background_tasks.add_task(
        run_pipeline_task, 
        task_id=task_id, 
        url=req.url.strip(), 
        max_clips=req.max_clips, 
        layout=req.layout,
        whisper_model=req.whisper_model
    )

    return {"task_id": task_id}

@app.get("/api/status/{task_id}")
async def get_task_status(task_id: str):
    """API endpoint to poll current processing status."""
    if task_id not in tasks_status:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks_status[task_id]

@app.get("/api/download/{folder_name}/{filename}")
async def download_rendered_clip(folder_name: str, filename: str):
    """API endpoint serving rendered 9:16 MP4 video files for preview & download."""
    file_path = config.OUTPUT_DIR / folder_name / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path, media_type="video/mp4", filename=filename)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
