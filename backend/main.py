"""Backend API (FastAPI). It also serves the frontend page."""
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from backend.analyzer import analyze_resume, extract_text_from_pdf

app = FastAPI(title="Resume Analyzer")

MAX_SIZE = 10 * 1024 * 1024  # 10 MB


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...), job_description: str = Form("")):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file.")

    data = await file.read()
    if len(data) > MAX_SIZE:
        raise HTTPException(400, "The PDF is too large (max 10 MB).")

    try:
        text = await run_in_threadpool(extract_text_from_pdf, data)
        analysis = await run_in_threadpool(analyze_resume, text, job_description.strip() or None)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    except Exception as e:
        raise HTTPException(500, f"Something went wrong: {e}")

    return {"analysis": analysis}


# Serve the frontend (index.html, style.css, script.js) at "/"
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
