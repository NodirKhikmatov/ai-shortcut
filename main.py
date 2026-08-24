#!/usr/bin/env python3
"""
Local YouTube-to-Shorts Video Cutter Pipeline (Mac M1)

100% Free & Local • Apple Silicon Accelerated • faster-whisper • Ollama (Qwen) • FFmpeg 9:16
Usage:
  python main.py "YOUTUBE_URL" [--max-clips 5]
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

import config
from downloader import download_youtube_video, validate_youtube_url, sanitize_filename
from transcriber import transcribe_audio, save_transcript_as_json, save_transcript_as_srt
from clip_selector import select_interesting_clips, ClipSelectionResult, generate_social_bios
from subtitle import generate_clip_ass_subtitles, generate_clip_srt_subtitles, burn_subtitles_into_video
from video_processor import process_clip_to_vertical

console = Console()

def run_youtube_shorts_pipeline(
    youtube_url: str, 
    max_clips: int = 5,
    layout_mode: str = "blur_background"
) -> Path:
    """
    Executes the complete local YouTube-to-Shorts creation pipeline.
    
    Args:
        youtube_url: Valid YouTube link
        max_clips: Maximum short clips to extract (5-10)
        layout_mode: 'blur_background' or 'center_crop'
        
    Returns:
        Path to output directory containing final MP4 files and metadata.json
    """
    console.print(Panel.fit(
        "[bold cyan]Local Mac M1 YouTube-to-Shorts Video Cutter[/bold cyan]\n"
        "[dim]100% Free • Local Whisper Speech Recognition • Local Ollama LLM • FFmpeg 9:16[/dim]",
        border_style="cyan"
    ))

    # Step 1: Validate URL
    console.rule("[bold blue]Step 1/10: Validating YouTube URL")
    clean_url = youtube_url.strip()
    if not validate_youtube_url(clean_url):
        console.print(f"[bold red]❌ Invalid YouTube URL provided: '{clean_url}'[/bold red]")
        sys.exit(1)
    console.print(f"✅ URL Validated: [cyan]{clean_url}[/cyan]")

    # Step 2: Download Video & Extract Audio with yt-dlp
    console.rule("[bold blue]Step 2/10: Downloading Video & Extracting Speech Audio (yt-dlp)")
    download_res = download_youtube_video(clean_url)
    
    video_title = download_res.title
    sanitized_folder_name = sanitize_filename(video_title)
    
    # Target output folder: output/<video_name>/
    video_output_dir = config.OUTPUT_DIR / sanitized_folder_name
    video_output_dir.mkdir(parents=True, exist_ok=True)

    # Step 3 & 4: Transcribe Speech with faster-whisper & Save Transcript
    console.rule("[bold blue]Steps 3 & 4/10: Local Speech Recognition (faster-whisper) & Saving Transcript")
    transcription_res = transcribe_audio(download_res.audio_path)

    if not transcription_res.has_speech or not transcription_res.segments:
        console.print("[bold yellow]⚠️ No clear speech detected in audio file. Proceeding with fallback clips...[/bold yellow]")

    # Save full transcript files in temp directory
    json_transcript_path = config.TEMP_DIR / f"{sanitized_folder_name}_transcript.json"
    srt_transcript_path = config.TEMP_DIR / f"{sanitized_folder_name}_transcript.srt"
    
    save_transcript_as_json(transcription_res, json_transcript_path)
    save_transcript_as_srt(transcription_res, srt_transcript_path)

    # Step 5 & 6: Query Local Ollama (Qwen) to Select Best 5-10 Short Clips
    console.rule(f"[bold blue]Steps 5 & 6/10: Viral Hook Detection (Ollama {config.OLLAMA_MODEL})")
    selection_res: ClipSelectionResult = select_interesting_clips(
        transcription_res.to_dict(),
        model_name=config.OLLAMA_MODEL,
        max_clips=max_clips
    )

    clips_to_process = selection_res.clips
    if not clips_to_process:
        console.print("[bold red]❌ Failed to select target clips. Exiting.[/bold red]")
        sys.exit(1)

    console.print(f"[bold green]Selected {len(clips_to_process)} high-hook clips for processing![/bold green]\n")

    # Step 7, 8, 9 & 10: Cut Clips, Convert to 9:16, Burn Subtitles & Export MP4s
    console.rule("[bold blue]Steps 7-10/10: Cutting Clips, 9:16 Vertical Crop & Subtitle Burn")
    
    metadata_clips = []
    successful_renders = 0

    for idx, clip in enumerate(clips_to_process, start=1):
        clip_sanitized_title = sanitize_filename(clip.title)
        out_filename = f"short_{idx}_{clip_sanitized_title}.mp4"
        raw_cut_path = config.TEMP_DIR / f"{sanitized_folder_name}_raw_short_{idx}.mp4"
        sub_ass_path = config.TEMP_DIR / f"{sanitized_folder_name}_sub_{idx}.ass"
        sub_srt_path = config.TEMP_DIR / f"{sanitized_folder_name}_sub_{idx}.srt"
        final_mp4_path = video_output_dir / out_filename

        console.print(f"\n[bold yellow]🎬 Processing Short {idx}/{len(clips_to_process)}: '{clip.title}'[/bold yellow]")
        console.print(f"⏱️ Bounds: {clip.start:.1f}s ➔ {clip.end:.1f}s (Duration: {clip.end - clip.start:.1f}s | Score: {clip.score}/10)")
        console.print(f"💡 Reason: [dim]{clip.reason}[/dim]")

        # Fault Tolerance: One failed clip does not crash the entire pipeline
        try:
            # 7 & 8. Cut & Convert clip to 1080x1920 vertical 9:16 layout
            process_clip_to_vertical(
                video_path=download_res.video_path,
                start_time=clip.start,
                end_time=clip.end,
                output_path=raw_cut_path,
                layout_mode=layout_mode
            )

            # 9. Generate clip subtitles relative to start timestamp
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

            # Burn/Embed subtitles into final output MP4
            burn_subtitles_into_video(
                input_video=raw_cut_path,
                subtitle_path=sub_ass_path if sub_ass_path.exists() else sub_srt_path,
                output_video=final_mp4_path
            )

            successful_renders += 1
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
            
            console.print(f"✨ Successfully exported short #{idx}: [green]{final_mp4_path.name}[/green]")

        except Exception as clip_err:
            console.print(f"[bold red]⚠️ Error rendering clip #{idx} ('{clip.title}'): {clip_err}[/bold red]")
            console.print("[dim]Continuing pipeline for remaining clips...[/dim]")

    # Save Pipeline Metadata JSON in output/<video_name>/metadata.json
    metadata_json_path = video_output_dir / "metadata.json"
    metadata_content = {
        "original_url": clean_url,
        "video_title": video_title,
        "video_id": download_res.video_id,
        "processed_at": datetime.now().isoformat(),
        "total_clips_requested": len(clips_to_process),
        "successful_clips": successful_renders,
        "clips": metadata_clips
    }

    with open(metadata_json_path, "w", encoding="utf-8") as f:
        json.dump(metadata_content, f, indent=2, ensure_ascii=False)

    # Final Pipeline Summary Display
    console.rule("[bold green]🎉 YouTube-to-Shorts Pipeline Completed!")
    
    summary_table = Table(title=f"Generated Shorts for: '{video_title}'")
    summary_table.add_column("#", style="dim")
    summary_table.add_column("Title", style="bold white")
    summary_table.add_column("Time Range", style="cyan")
    summary_table.add_column("Score", style="yellow")
    summary_table.add_column("Saved File", style="green")

    for clip_info in metadata_clips:
        summary_table.add_row(
            str(clip_info["clip_id"]),
            clip_info["title"],
            f"{clip_info['start_time']}s - {clip_info['end_time']}s ({clip_info['duration']}s)",
            f"{clip_info['score']}/10",
            clip_info["output_filename"]
        )

    console.print(summary_table)
    console.print(f"\n📂 Output Folder: [cyan]{video_output_dir.resolve()}[/cyan]")
    console.print(f"📄 Metadata File: [cyan]{metadata_json_path.resolve()}[/cyan]")

    return video_output_dir

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local Mac M1 YouTube-to-Shorts Video Cutter Pipeline")
    parser.add_argument("url", nargs="?", help="YouTube video URL")
    parser.add_argument("--max-clips", type=int, default=5, help="Number of short clips to select (default: 5)")
    parser.add_argument("--layout", type=str, choices=["blur_background", "center_crop"], default="blur_background", help="Vertical 9:16 layout style")

    args = parser.parse_args()

    url = args.url
    if not url:
        url = console.input("[bold yellow]Enter YouTube Video URL: [/bold yellow]").strip()

    if not url:
        console.print("[bold red]No YouTube URL provided. Exiting.[/bold red]")
        sys.exit(1)

    run_youtube_shorts_pipeline(url, max_clips=args.max_clips, layout_mode=args.layout)
