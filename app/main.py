import os
import shutil
import secrets
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import UPLOAD_DIR, OUTPUT_DIR, DEFAULT_VOICE, MAX_CHARS_PER_SECTION, MAX_SECTIONS
from app.services.parser import iter_sections
from app.services.tts import text_to_mp3
from app.services.zipper import make_zip_from_folder
from app.services.job_store import write_status, read_status

app = FastAPI(title="Document to Audio (Edge TTS)", version="1.0")


class ProcessResponse(BaseModel):
    job_id: str
    status_url: str
    download_url: str


def _save_upload_to_disk(upload: UploadFile, dst_path: str) -> None:
    """
    Save uploaded file to disk in chunks (memory efficient).
    """
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "wb") as out:
        while True:
            chunk = upload.file.read(1024 * 1024)  # 1MB
            if not chunk:
                break
            out.write(chunk)


async def _process_job(job_id: str, src_path: str, voice: str) -> None:
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    audio_dir = os.path.join(job_dir, "audio")
    zip_path = os.path.join(job_dir, "audio.zip")

    os.makedirs(audio_dir, exist_ok=True)

    status = {
        "status": "processing",
        "job_id": job_id,
        "voice": voice,
        "sections_done": 0,
        "sections_total": None,
        "zip_ready": False,
        "error": None,
    }
    write_status(job_dir, status)

    try:
        count = 0
        for section in iter_sections(src_path, MAX_CHARS_PER_SECTION):
            count += 1
            if count > MAX_SECTIONS:
                raise ValueError(f"Too many sections (> {MAX_SECTIONS}). Reduce document size or increase limits.")

            mp3_name = f"section_{count:04d}.mp3"
            mp3_path = os.path.join(audio_dir, mp3_name)

            await text_to_mp3(section, mp3_path, voice)

            status["sections_done"] = count
            write_status(job_dir, status)

        # zip all mp3
        make_zip_from_folder(audio_dir, zip_path)

        status["status"] = "done"
        status["zip_ready"] = True
        write_status(job_dir, status)

    except Exception as e:
        status["status"] = "failed"
        status["error"] = str(e)
        write_status(job_dir, status)


@app.get("/")
def home():
    return {
        "message": "Upload a .txt or .pdf to /process. Then check /status/{job_id} and download /download/{job_id}"
    }


@app.post("/process", response_model=ProcessResponse)
async def process_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    voice: str = DEFAULT_VOICE
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in [".txt", ".pdf"]:
        raise HTTPException(status_code=400, detail="Only .txt and .pdf files are supported.")

    # Job id without uuid/time
    job_id = secrets.token_hex(8)
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)

    # Save upload to disk
    safe_name = f"upload{ext}"
    dst_path = os.path.join(UPLOAD_DIR, f"{job_id}_{safe_name}")
    try:
        _save_upload_to_disk(file, dst_path)
    finally:
        file.file.close()

    # init status immediately
    write_status(job_dir, {
        "status": "queued",
        "job_id": job_id,
        "voice": voice,
        "sections_done": 0,
        "sections_total": None,
        "zip_ready": False,
        "error": None,
    })

    # Process in background (non-blocking)
    background_tasks.add_task(_process_job, job_id, dst_path, voice)

    return ProcessResponse(
        job_id=job_id,
        status_url=f"/status/{job_id}",
        download_url=f"/download/{job_id}"
    )


@app.get("/status/{job_id}")
def job_status(job_id: str):
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    if not os.path.exists(job_dir):
        raise HTTPException(status_code=404, detail="Job not found")
    return read_status(job_dir)


@app.get("/download/{job_id}")
def download_zip(job_id: str):
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    if not os.path.exists(job_dir):
        raise HTTPException(status_code=404, detail="Job not found")

    st = read_status(job_dir)
    zip_path = os.path.join(job_dir, "audio.zip")
    if st.get("status") != "done" or not os.path.exists(zip_path):
        raise HTTPException(status_code=400, detail="ZIP not ready yet. Check /status first.")

    return FileResponse(zip_path, media_type="application/zip", filename=f"{job_id}_audio.zip")
