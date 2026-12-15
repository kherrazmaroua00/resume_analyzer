"""Core logic: read a PDF resume and ask Gemini for a structured (JSON) review."""
import io
import json
import os
import re
import time

import pdfplumber
import pytesseract
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pdf2image import convert_from_bytes

load_dotenv()

# Models to try, in order. If one is busy (503), the next one is used.
MODELS = os.getenv(
    "GEMINI_MODELS",
    "gemini-3.1-flash-lite,gemini-3.5-flash,gemini-2.5-flash,gemma-4-31b-it",
).split(",")

_client = None


def get_client():
    """Create the Gemini client once, the first time we need it."""
    global _client
    if _client is None:
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("GOOGLE_API_KEY is missing. Add it to your .env file.")
        _client = genai.Client(api_key=api_key)
    return _client


# ---------------------------------------------------------------- PDF -> text
def extract_text_from_pdf(pdf_bytes: bytes, ocr_lang: str = "eng") -> str:
    """Read each page: normal text first, OCR only for scanned pages."""
    texts = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                texts.append(page_text)
            else:
                try:
                    image = convert_from_bytes(pdf_bytes, first_page=i + 1, last_page=i + 1)[0]
                    texts.append(pytesseract.image_to_string(image, lang=ocr_lang))
                except Exception as e:  # OCR tools missing or page unreadable
                    print(f"OCR failed on page {i + 1}: {e}")
    return "\n".join(texts).strip()


# ---------------------------------------------------------------- prompt
INSTRUCTIONS = """
You are a senior technical recruiter and HR expert (Data Science, ML, AI, DevOps, Web Dev, Software, Data Engineering...).
Review the resume below honestly and strictly, like a real recruiter would.

Return ONLY valid JSON (no markdown, no extra text) with exactly this structure:
{
  "candidate_name": "name from the resume, or 'Candidate'",
  "target_role": "the role this profile fits best (or the job description's role if one is given)",
  "overall_score": 0-100,
  "summary": "2 short sentences: the overall verdict",
  "category_scores": [
    {"name": "Technical skills", "score": 0-100},
    {"name": "Experience", "score": 0-100},
    {"name": "Projects", "score": 0-100},
    {"name": "Education", "score": 0-100},
    {"name": "Presentation & clarity", "score": 0-100}
  ],
  "strengths": [{"title": "short title", "detail": "max 25 words"}],
  "weaknesses": [{"title": "short title", "detail": "max 25 words, say how to fix it"}],
  "skills_present": ["skill", "..."],
  "skills_to_add": ["skill", "..."],
  "courses": [{"name": "real, well-known course", "platform": "Coursera / Udemy / ...", "why": "max 15 words"}],
  "job_match": null
}

Rules:
- All scores are integers from 0 to 100.
- 3 to 5 strengths, 3 to 5 weaknesses, 4 to 8 skills_to_add, 3 to 5 courses.
- If a job description is given, replace null in "job_match" with:
  {"match_score": 0-100, "matched": ["requirement the candidate meets"], "missing": ["requirement the candidate lacks"], "verdict": "1 sentence"}
- If no job description is given, keep "job_match": null.
"""


# ---------------------------------------------------------------- JSON helpers
def parse_json(text: str) -> dict:
    """Get the JSON object out of the model's answer (even if wrapped in ```json)."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def _score(x) -> int:
    try:
        return max(0, min(100, int(round(float(x)))))
    except (TypeError, ValueError):
        return 0


def _list(x) -> list:
    return x if isinstance(x, list) else []


def normalize(d: dict) -> dict:
    """Make sure every field exists and every score is a clean 0-100 integer."""
    job = d.get("job_match")
    if isinstance(job, dict):
        job = {
            "match_score": _score(job.get("match_score")),
            "matched": [str(s) for s in _list(job.get("matched"))],
            "missing": [str(s) for s in _list(job.get("missing"))],
            "verdict": str(job.get("verdict", "")),
        }
    else:
        job = None

    return {
        "candidate_name": str(d.get("candidate_name") or "Candidate"),
        "target_role": str(d.get("target_role") or ""),
        "overall_score": _score(d.get("overall_score")),
        "summary": str(d.get("summary", "")),
        "category_scores": [
            {"name": str(c.get("name", "")), "score": _score(c.get("score"))}
            for c in _list(d.get("category_scores")) if isinstance(c, dict)
        ],
        "strengths": [
            {"title": str(s.get("title", "")), "detail": str(s.get("detail", ""))}
            for s in _list(d.get("strengths")) if isinstance(s, dict)
        ],
        "weaknesses": [
            {"title": str(s.get("title", "")), "detail": str(s.get("detail", ""))}
            for s in _list(d.get("weaknesses")) if isinstance(s, dict)
        ],
        "skills_present": [str(s) for s in _list(d.get("skills_present"))],
        "skills_to_add": [str(s) for s in _list(d.get("skills_to_add"))],
        "courses": [
            {"name": str(c.get("name", "")), "platform": str(c.get("platform", "")), "why": str(c.get("why", ""))}
            for c in _list(d.get("courses")) if isinstance(c, dict)
        ],
        "job_match": job,
    }


# ---------------------------------------------------------------- Gemini
def ask_gemini_json(prompt: str, rounds: int = 3) -> dict:
    """Try each model until one answers with valid JSON."""
    client = get_client()
    json_mode = types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3)
    for attempt in range(rounds):
        for model in MODELS:
            model = model.strip()
            for config in (json_mode, None):  # some models (e.g. Gemma) don't support JSON mode
                try:
                    r = client.models.generate_content(model=model, contents=prompt, config=config)
                    result = normalize(parse_json(r.text))
                    print(f"Answered by {model}")
                    return result
                except genai.errors.ClientError as e:  # 4xx: maybe JSON mode unsupported -> retry without it
                    print(f"{model}: {str(e)[:60]}")
                    if config is None or "429" in str(e):
                        break
                except Exception as e:  # busy (503), bad JSON, network...
                    print(f"{model}: {str(e)[:60]}")
                    break
        time.sleep(2 * (attempt + 1))  # wait 2s, 4s, 6s
    raise RuntimeError("All Gemini models are busy right now. Please try again in a few minutes.")


def analyze_resume(resume_text: str, job_description: str | None = None) -> dict:
    if not resume_text:
        raise ValueError("No text could be read from this PDF.")

    prompt = INSTRUCTIONS + "\n\nRESUME:\n" + resume_text
    if job_description:
        prompt += "\n\nJOB DESCRIPTION:\n" + job_description
    return ask_gemini_json(prompt)
