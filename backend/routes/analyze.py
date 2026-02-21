"""
routes/analyze.py — Blueprint that exposes the /api/analyze endpoint.

Responsibilities:
  - Validate the incoming multipart request (PDF file + job_description).
  - Delegate parsing and analysis to service modules.
  - Return a structured JSON response.
"""

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename

from services.pdf_parser import extract_text_from_pdf
from services.scoring import compute_scores
from services.llm_analysis import run_llm_analysis
from utils.text_cleaner import clean_text

analyze_bp = Blueprint("analyze", __name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _allowed_file(filename: str) -> bool:
    """Return True only if the uploaded file has a PDF extension."""
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"pdf"})
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@analyze_bp.post("/analyze")
def analyze():
    """
    POST /api/analyze
    -----------------
    Form-data fields:
      • cv_file        (file)    — PDF résumé / CV
      • job_description (string) — Plain-text job description

    Returns:
      JSON object with scoring results and analysis placeholders.
    """

    # ── 1. Validate file presence ──────────────────────────────────────────
    if "cv_file" not in request.files:
        return jsonify({"error": "No CV file uploaded. Use the field name 'cv_file'."}), 400

    cv_file = request.files["cv_file"]

    if cv_file.filename == "":
        return jsonify({"error": "Uploaded file has no filename."}), 400

    if not _allowed_file(cv_file.filename):
        return jsonify({"error": "Only PDF files are accepted."}), 415

    # ── 2. Validate job description ────────────────────────────────────────
    job_description: str = request.form.get("job_description", "").strip()
    if not job_description:
        return jsonify({"error": "job_description is required."}), 400

    # ── 3. Extract & clean CV text ─────────────────────────────────────────
    filename = secure_filename(cv_file.filename)
    try:
        raw_cv_text: str = extract_text_from_pdf(cv_file.stream)
    except Exception as exc:
        current_app.logger.error("PDF extraction failed for '%s': %s", filename, exc)
        return jsonify({"error": "Failed to parse the PDF. Ensure the file is not corrupted."}), 422

    cv_text: str = clean_text(raw_cv_text)
    jd_text: str = clean_text(job_description)

    if not cv_text:
        return jsonify({"error": "Could not extract readable text from the PDF."}), 422

    # ── 4. Scoring (keyword-based, rule-based) ─────────────────────────────
    score_result: dict = compute_scores(cv_text, jd_text)

    # ── 5. LLM Analysis — receives computed scores for contextual prompting ──
    llm_result: dict = run_llm_analysis(cv_text, jd_text, scores=score_result)

    # ── 6. Compose response ────────────────────────────────────────────────
    response = {
        # Top-level scores (from scoring engine)
        "cv_score":               score_result.get("cv_score", 0),
        "keyword_match_score":    score_result.get("keyword_match_score", 0),
        "keyword_match_pct":      score_result.get("keyword_match_pct", 0.0),
        "impact_score":           score_result.get("impact_score", 0),
        "action_verb_score":      score_result.get("action_verb_score", 0),
        "structure_score":        score_result.get("structure_score", 0),
        # Keyword detail
        "missing_keywords":       score_result.get("missing_keywords", []),
        "matched_keywords":       score_result.get("matched_keywords", []),
        # Evidence lists
        "found_action_verbs":     score_result.get("found_action_verbs", []),
        "quantified_hits":        score_result.get("quantified_hits", []),
        "found_sections":         score_result.get("found_sections", []),
        # LLM qualitative layer
        "analysis":               llm_result,
    }

    return jsonify(response), 200