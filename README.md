# 📄 Resume Analyzer

An AI-powered resume reviewer built with **Python** and **Google Gemini**.
Upload a resume (PDF), and get a professional HR-style review: profile fit, current skills, skills to add, recommended courses, strengths and weaknesses. You can also compare the resume against a specific **job description**.

---

## ✨ Features

- **PDF text extraction**: reads normal PDFs with `pdfplumber`
- **OCR fallback**: reads scanned PDFs with `pdf2image` + `pytesseract`
- **AI analysis with Gemini**: an HR/technical review of the resume
- **Job matching** (optional): compares the resume to a job description
- **Model fallback**: if one Gemini model is busy (503), the app automatically tries another one

---

## 🧠 How it works

```
Resume (PDF) ──► Text extraction ──► Prompt + resume text ──► Gemini ──► HR review
                (pdfplumber / OCR)     (+ job description)
```

---

## 📁 Project structure

```
resume_analyzer/
├── app.py                  # Main application
├── resume_analyzer.ipynb   # Notebook (step-by-step development & tests)
├── requirements.txt        # Python dependencies
├── .gitignore              # Keeps .env and personal files out of Git
└── README.md
```

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/kherrazmaroua00/resume_analyzer.git
cd resume_analyzer
```

### 2. Install the Python libraries

```bash
pip install -r requirements.txt
```

### 3. Install the system tools for OCR

These are needed only for **scanned** PDFs.

**macOS**
```bash
brew install tesseract poppler
```

**Ubuntu / Debian**
```bash
sudo apt-get install tesseract-ocr poppler-utils
```

**Windows**: install [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) and [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases), then add them to your PATH.

### 4. Add your Gemini API key

Get a free key from [Google AI Studio](https://aistudio.google.com/apikey), then create a `.env` file in the project folder:

```
GOOGLE_API_KEY=your_api_key_here
```

> ⚠️ Never share or commit your `.env` file. It is already listed in `.gitignore`.

---

## 🚀 Usage

### Run the app

```bash
streamlit run app.py
```

### Or use the notebook

Open `resume_analyzer.ipynb` and run the cells from top to bottom:

```python
text = extract_text_from_pdf("resume.pdf")

# General review
print(analyze_resume(text))

# Review against a job description
job = "Junior Data Scientist: Python, Pandas, SQL, scikit-learn, data visualization."
print(analyze_resume(text, job_description=job))
```

---

## 📝 Example output

```
### 1. Does the profile fit the role?
Current Fit: Moderate (4/10) ...

### 2. Skills you already have
Python, SQL, PostgreSQL, Jupyter, Git ...

### 3. Skills to add
Pandas, NumPy, Scikit-learn, EDA, Streamlit ...

### 4. Courses to take
...

### 5. Strengths and weaknesses
...
```

---

## 🛠️ Built with

- [Python](https://www.python.org/)
- [Google Gemini API](https://ai.google.dev/) (`google-genai`)
- [pdfplumber](https://github.com/jsvine/pdfplumber)
- [pytesseract](https://github.com/madmaze/pytesseract) + [pdf2image](https://github.com/Belval/pdf2image)
- [python-dotenv](https://github.com/theskumar/python-dotenv)

---

## ⚠️ Troubleshooting

| Error | Meaning | Fix |
|---|---|---|
| `503 UNAVAILABLE` | Gemini servers are busy | Wait and retry; the app tries backup models automatically |
| `404 NOT_FOUND` | Model name doesn't exist anymore | Use a current model (list them with `client.models.list()`) |
| `TesseractNotFoundError` | Tesseract not installed | Install it (see step 3) |
| `PDFInfoNotInstalledError` | Poppler not installed | Install it (see step 3) |

---

## 👩‍💻 Author

**Maroua Kherraz** · AI & Data Science student
GitHub: [@kherrazmaroua00](https://github.com/kherrazmaroua00)
