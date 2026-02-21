# CV Analyzer API — Flask Backend

AI-powered CV analysis tool for Kenyan graduates applying to banking and consulting roles.

---

## Project Structure

```
cv_analyzer/
├── app.py                  # Application factory & entry point
├── routes/
│   └── analyze.py          # POST /api/analyze endpoint
├── services/
│   ├── pdf_parser.py       # PDF text extraction (PyMuPDF)
│   ├── scoring.py          # Rule-based keyword & impact scoring
│   └── llm_analysis.py     # LLM deep analysis (Phase 3 stub)
├── utils/
│   └── text_cleaner.py     # Text normalisation utilities
├── requirements.txt
└── .env.example
```

---

## Quick Start

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env as needed

# 4. Run development server
python app.py
```

The API will be available at `http://localhost:5000`.

---

## API Reference

### `POST /api/analyze`

Analyses a CV PDF against a job description.

**Request** — `multipart/form-data`

| Field             | Type   | Required | Description                     |
|-------------------|--------|----------|---------------------------------|
| `cv_file`         | File   | Yes      | PDF résumé (max 10 MB)          |
| `job_description` | String | Yes      | Plain-text job description      |

**Response** — `200 OK`

```json
{
  "cv_score": 72,
  "keyword_match": 80.0,
  "missing_keywords": ["risk management", "ifrs"],
  "impact_score": 60,
  "analysis": {
    "summary": "",
    "strengths": [],
    "weaknesses": [],
    "fit_score": 0,
    "recommendations": [],
    "kenya_market_notes": ""
  }
}
```

**Error responses**

| Status | Reason                                      |
|--------|---------------------------------------------|
| 400    | Missing file or job_description             |
| 415    | Non-PDF file uploaded                       |
| 422    | Corrupt PDF or no extractable text          |

### `GET /health`

```json
{ "status": "ok", "service": "CV Analyzer API" }
```

---

## Development Roadmap

| Phase | Feature                                          | Status      |
|-------|--------------------------------------------------|-------------|
| 1     | PDF parsing + rule-based keyword scoring         | ✅ Complete  |
| 2     | TF-IDF weighted keyword matching                 | 🔜 Next      |
| 3     | LLM deep analysis (Anthropic Claude / OpenAI)    | 🔜 Planned   |
| 4     | Redis caching + async task queue (Celery)        | 🔜 Planned   |

---

## Production Deployment

```bash
# Run with Gunicorn (4 workers)
gunicorn "app:create_app()" --workers 4 --bind 0.0.0.0:5000
```