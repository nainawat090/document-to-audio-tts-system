## Document to Audio (Edge TTS) - FastAPI

### Setup
Create venv, activate it, then:

pip install -r requirements.txt

### Run
python -m uvicorn app.main:app --reload

### Use
Open Swagger:
http://127.0.0.1:8000/docs

1) POST /process
- Upload a .txt or .pdf
- Optional: voice (default hi-IN-SwaraNeural)

Response returns job_id and URLs.

2) GET /status/{job_id}
Check progress.

3) GET /download/{job_id}
Download audio.zip containing section_0001.mp3 ... etc.

### Notes
- PDF extraction works for text PDFs. Scanned PDFs need OCR (not included).
- Audio generation is sequential and writes to disk for memory efficiency.
