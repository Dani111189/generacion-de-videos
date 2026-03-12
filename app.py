import shutil
import threading
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import ffmpeg
import requests
from deep_translator import GoogleTranslator
from flask import Flask, jsonify, render_template, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
FRAMES_DIR = OUTPUTS_DIR / "frames"

OUTPUTS_DIR.mkdir(exist_ok=True)
FRAMES_DIR.mkdir(exist_ok=True)

app = Flask(__name__)

jobs = {}
jobs_lock = threading.Lock()


ALLOWED_DURATIONS = {10, 20, 30}
ALLOWED_FPS = {6, 12, 24}


def build_pollinations_url(prompt: str) -> str:
    encoded_prompt = quote(prompt)
    return f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=576&nologo=true"


def translate_to_english(text: str) -> str:
    return GoogleTranslator(source="auto", target="en").translate(text)


def write_job_state(job_id: str, **updates):
    with jobs_lock:
        if job_id in jobs:
            jobs[job_id].update(updates)


def fetch_frame_image(prompt: str, frame_number: int) -> bytes:
    frame_prompt = (
        f"{prompt}, cinematic story frame {frame_number}, coherent sequence, detailed lighting"
    )
    response = requests.get(build_pollinations_url(frame_prompt), timeout=60)
    response.raise_for_status()
    return response.content


def generate_video_job(job_id: str, prompt: str, duration: int, fps: int):
    total_frames = duration * fps
    job_frames_dir = FRAMES_DIR / job_id
    job_frames_dir.mkdir(parents=True, exist_ok=True)

    try:
        translated_prompt = translate_to_english(prompt)
        write_job_state(job_id, translated_prompt=translated_prompt)

        first_image = fetch_frame_image(translated_prompt, 1)
        first_frame_path = job_frames_dir / "frame_00001.jpg"
        first_frame_path.write_bytes(first_image)

        thumbnail_name = f"{job_id}_thumb.jpg"
        thumbnail_path = OUTPUTS_DIR / thumbnail_name
        thumbnail_path.write_bytes(first_image)

        write_job_state(
            job_id,
            status="thumbnail_ready",
            thumbnail=f"/outputs/{thumbnail_name}",
            progress_text=f"Generating frame 1 of {total_frames}...",
            generated_frames=1,
            total_frames=total_frames,
        )

        for frame_num in range(2, total_frames + 1):
            image_bytes = fetch_frame_image(translated_prompt, frame_num)
            frame_path = job_frames_dir / f"frame_{frame_num:05d}.jpg"
            frame_path.write_bytes(image_bytes)
            write_job_state(
                job_id,
                status="generating",
                progress_text=f"Generating frame {frame_num} of {total_frames}...",
                generated_frames=frame_num,
            )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_id = job_id.replace("-", "")[:8]
        video_name = f"frameforge_{timestamp}_{safe_id}.mp4"
        video_path = OUTPUTS_DIR / video_name
        video_thumbnail_name = f"{Path(video_name).stem}_thumb.jpg"
        video_thumbnail_path = OUTPUTS_DIR / video_thumbnail_name

        (
            ffmpeg.input(str(job_frames_dir / "frame_%05d.jpg"), framerate=fps)
            .output(str(video_path), vcodec="libx264", pix_fmt="yuv420p", r=fps)
            .overwrite_output()
            .run(quiet=True)
        )
        shutil.copyfile(thumbnail_path, video_thumbnail_path)

        write_job_state(
            job_id,
            status="done",
            progress_text="Video complete!",
            video_url=f"/outputs/{video_name}",
            download_url=f"/outputs/{video_name}",
            generated_frames=total_frames,
        )
    except Exception as exc:
        write_job_state(
            job_id,
            status="error",
            error_message=f"{type(exc).__name__}: {exc}",
        )
    finally:
        shutil.rmtree(job_frames_dir, ignore_errors=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/start-generation", methods=["POST"])
def start_generation():
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()

    try:
        duration = int(data.get("duration", 10))
        fps = int(data.get("fps", 6))
    except (TypeError, ValueError):
        return jsonify({"error": "Duration and FPS must be numbers."}), 400

    if not prompt:
        return jsonify({"error": "Prompt is required."}), 400
    if duration not in ALLOWED_DURATIONS:
        return jsonify({"error": "Duration must be one of 10, 20, or 30 seconds."}), 400
    if fps not in ALLOWED_FPS:
        return jsonify({"error": "FPS must be one of 6, 12, or 24."}), 400

    job_id = str(uuid.uuid4())
    with jobs_lock:
        jobs[job_id] = {
            "status": "queued",
            "progress_text": "Queued...",
            "generated_frames": 0,
            "total_frames": duration * fps,
            "thumbnail": None,
            "video_url": None,
            "download_url": None,
            "error_message": None,
            "translated_prompt": None,
        }

    thread = threading.Thread(
        target=generate_video_job,
        args=(job_id, prompt, duration, fps),
        daemon=True,
    )
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/job-status/<job_id>")
def job_status(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found."}), 404
    return jsonify(job)


@app.route("/gallery")
def gallery():
    videos = sorted(OUTPUTS_DIR.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    items = []
    for video in videos:
        stem = video.stem
        thumb = OUTPUTS_DIR / f"{stem}_thumb.jpg"
        if not thumb.exists():
            fallback = sorted(OUTPUTS_DIR.glob("*_thumb.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
            thumb_url = f"/outputs/{fallback[0].name}" if fallback else None
        else:
            thumb_url = f"/outputs/{thumb.name}"

        items.append(
            {
                "name": video.name,
                "video_url": f"/outputs/{video.name}",
                "download_url": f"/outputs/{video.name}",
                "thumbnail": thumb_url,
                "created_at": datetime.fromtimestamp(video.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            }
        )
    return jsonify(items)


@app.route("/outputs/<path:filename>")
def serve_outputs(filename):
    return send_from_directory(OUTPUTS_DIR, filename)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
