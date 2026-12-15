# Resume Analyzer

A web app that reviews a resume the way a recruiter would. Upload a PDF, optionally paste a job description, and get a visual report: an overall score and rank, a score for each part of the resume, strengths and weaknesses, the skills to add, and courses to take.

Built with **FastAPI**, **Google Gemini** and plain **HTML, CSS and JavaScript**.

![Report preview](docs/preview.png)
<sub>Example report (sample data).</sub>

---

## Features

- **Overall score and rank**: a score out of 100 and a rank from A (excellent) to D (needs work)
- **Score breakdown**: technical skills, experience, projects, education, presentation
- **Strengths in green, weaknesses in red**, each with a short explanation of how to fix it
- **Skills**: what is already on the resume and what is worth adding
- **Recommended courses** to close the gaps
- **Job match** (optional): a match percentage, plus the requirements met and missing
- **Scanned PDFs supported**: OCR is used automatically on pages without text
- **Model fallback**: if a Gemini model is busy, the next one in the list is tried

---

## How it works

```
Browser ──PDF──► FastAPI ──► text extraction ──► Gemini (JSON) ──► report in the browser
                            (pdfplumber / OCR)
```

1. The page sends the PDF (and the job description, if any) to `POST /api/analyze`.
2. The backend reads the text with `pdfplumber`, or with Tesseract OCR for scanned pages.
3. Gemini is asked to answer in **JSON** (scores, lists of strengths, skills, courses...), not free text.
4. The backend checks the JSON (every score is cleaned to a whole number from 0 to 100) and returns it.
5. The page turns the numbers into the score ring, the bars and the colored lists.

---

## Project structure

```
resume_analyzer/
├── backend/
│   ├── analyzer.py         # PDF reading, prompt, Gemini call, JSON cleaning
│   └── main.py             # API routes; also serves the frontend
├── frontend/
│   ├── index.html          # Upload form and report container
│   ├── style.css
│   └── script.js           # Sends the PDF, draws the report
├── docs/preview.png
├── app.py                  # Run locally: python app.py
├── resume_analyzer.ipynb   # Notebook used during development
├── requirements.txt
├── Dockerfile              # Deployment image (includes the OCR tools)
├── render.yaml             # Render blueprint
└── README.md
```

---

## Run it locally

**1. Clone and install**
```bash
git clone https://github.com/kherrazmaroua00/resume_analyzer.git
cd resume_analyzer
pip install -r requirements.txt
```

**2. Install the OCR tools** (only needed for scanned PDFs)
```bash
brew install tesseract poppler                     # macOS
sudo apt-get install tesseract-ocr poppler-utils   # Ubuntu / Debian
```

**3. Add your Gemini API key.** Get one from [Google AI Studio](https://aistudio.google.com/apikey), then create a `.env` file in the project folder:
```
GOOGLE_API_KEY=your_api_key_here
```
> Never commit `.env`. It is already in `.gitignore`.

**4. Start the app**
```bash
python app.py
```
Then open [http://localhost:8000](http://localhost:8000).

---

## Deploy on Render (free)

1. Push the project to GitHub.
2. On [render.com](https://render.com), choose **New > Blueprint** and select this repository. Render reads `render.yaml`.
3. Paste your `GOOGLE_API_KEY` when asked.
4. When the build finishes, open the URL Render gives you.

The Dockerfile installs Tesseract and Poppler, so OCR also works online. On the free plan the app sleeps when nobody uses it, so the first visit can take about a minute.

---

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `GOOGLE_API_KEY` | yes | none | Your Gemini API key |
| `GEMINI_MODELS` | no | `gemini-3.1-flash-lite,gemini-3.5-flash,gemini-2.5-flash,gemma-4-31b-it` | Models to try, in order, separated by commas |
| `PORT` | no | `8000` | Port the server listens on |

---

## API

### `GET /api/health`
Returns `{"status": "ok"}`.

### `POST /api/analyze`
Form data:

| Field | Type | Required |
|---|---|---|
| `file` | PDF file (max 10 MB) | yes |
| `job_description` | text | no |

Example response (shortened):
```json
{
  "analysis": {
    "candidate_name": "Jane Doe",
    "target_role": "Junior Data Scientist",
    "overall_score": 68,
    "summary": "Solid programming base. Needs stronger data science projects.",
    "category_scores": [{ "name": "Technical skills", "score": 72 }],
    "strengths": [{ "title": "Python & SQL", "detail": "Core languages already listed." }],
    "weaknesses": [{ "title": "No portfolio", "detail": "Add two end-to-end ML projects." }],
    "skills_present": ["Python", "SQL"],
    "skills_to_add": ["Pandas", "Scikit-learn"],
    "courses": [{ "name": "Machine Learning Specialization", "platform": "Coursera", "why": "Solid ML foundations." }],
    "job_match": { "match_score": 55, "matched": ["Python"], "missing": ["scikit-learn"], "verdict": "Partial match." }
  }
}
```
`job_match` is `null` when no job description is sent. Interactive API docs are available at `/docs`.

---

## Troubleshooting

| Message | Meaning | Fix |
|---|---|---|
| `All Gemini models are busy` | Every model returned 503 (high demand) | Wait a few minutes and try again |
| `GOOGLE_API_KEY is missing` | No key found | Check `.env` locally, or the environment variables on Render |
| `No text could be read from this PDF` | Empty PDF, or OCR tools not installed | Install Tesseract and Poppler (step 2) |
| `404 NOT_FOUND` in the logs | A model name no longer exists | Update `GEMINI_MODELS` (list models with `client.models.list()`) |

---

## Built with

Python, FastAPI, Google Gemini (`google-genai`), pdfplumber, pytesseract, pdf2image, HTML, CSS, JavaScript.

---

## Author

**Maroua Kherraz**, AI & Data Science student. GitHub: [@kherrazmaroua00](https://github.com/kherrazmaroua00)

The reviews are generated by AI. Use them as advice, not as a final judgment.
