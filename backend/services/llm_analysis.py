"""
services/llm_analysis.py
════════════════════════
LLM-powered deep CV analysis with Gemini + Ollama fallback.

Priority:
  1. Google Gemini (gemini-2.0-flash) — best quality
  2. Ollama (llama3.2 locally) — free, offline fallback

Configuration (.env):
    GEMINI_API_KEY=your_key_here
    GEMINI_MODEL=gemini-2.0-flash

    OLLAMA_BASE_URL=http://localhost:11434   (default)
    OLLAMA_MODEL=llama3.2                   (default)

Ollama install:
    1. Download from https://ollama.com
    2. Run: ollama pull llama3.2
"""

from __future__ import annotations

import json
import logging
import os
import re
import textwrap
import urllib.request
import urllib.error
from typing import Any

logger = logging.getLogger(__name__)

# ── Gemini SDK (optional) ─────────────────────────────────────────────────────
try:
    from google import genai
    from google.genai import types as genai_types
    _GENAI_AVAILABLE = True
except ImportError:
    _GENAI_AVAILABLE = False
    logger.warning("google-genai not installed. Gemini unavailable.")


# ══════════════════════════════════════════════════════════════════════════════
# 1.  CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

# Gemini
_GEMINI_API_KEY: str  = os.getenv("GEMINI_API_KEY", "")
_GEMINI_MODEL: str    = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# Ollama
_OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
_OLLAMA_MODEL: str    = os.getenv("OLLAMA_MODEL", "llama3.2")
_OLLAMA_TIMEOUT: int  = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300"))

_CV_CHAR_LIMIT: int = 1_500
_JD_CHAR_LIMIT: int = 800

_EMPTY_RESULT: dict[str, Any] = {
    "weaknesses":        [],
    "bullet_rewrites":   [],
    "tone_feedback":     "",
    "strategic_summary": "",
    "keyword_gap":       [],
    "kenyan_audit":      "",
    "rewrite":           {},
    "next_step":         "",
}


# ══════════════════════════════════════════════════════════════════════════════
# 2.  PROMPT BUILDER
# ══════════════════════════════════════════════════════════════════════════════

def _build_prompt(cv_text: str, jd_text: str, scores: dict) -> str:
    cv_snippet = cv_text[:_CV_CHAR_LIMIT].strip()
    jd_snippet = jd_text[:_JD_CHAR_LIMIT].strip()

    score_block = textwrap.dedent(f"""
        Keyword Match : {scores.get('keyword_match_score', 'N/A')} / 100
        Impact Score  : {scores.get('impact_score', 'N/A')} / 100
        Action Verbs  : {scores.get('action_verb_score', 'N/A')} / 100
        CV Structure  : {scores.get('structure_score', 'N/A')} / 100
        Overall Score : {scores.get('cv_score', 'N/A')} / 100
        Missing JD Keywords: {', '.join(scores.get('missing_keywords', [])[:10]) or 'None'}
    """).strip()

    return textwrap.dedent(f"""
        You are a senior talent advisor at a top-tier Kenyan professional services firm
        (KCB Group, Equity Bank, Stanbic, McKinsey East Africa, Deloitte Kenya, PwC Nairobi).
        You review graduate CVs for banking and consulting roles daily.

        A CV has been automatically scored. Provide a detailed breakdown the candidate
        can act on immediately.

        AUTOMATED SCORES:
        {score_block}

        JOB DESCRIPTION:
        {jd_snippet}

        CANDIDATE CV:
        {cv_snippet}

        Return ONLY a valid JSON object. No markdown, no text outside the JSON.
        Use this EXACT schema:

        {{
          "weaknesses": [
            "<Weakness 1: specific gap vs the JD>",
            "<Weakness 2>",
            "<Weakness 3>"
          ],
          "bullet_rewrites": [
            {{
              "original": "<weak bullet from CV>",
              "improved": "<rewritten: Action verb + what + metric + outcome>",
              "reason": "<one sentence why this is stronger>"
            }},
            {{"original": "...", "improved": "...", "reason": "..."}},
            {{"original": "...", "improved": "...", "reason": "..."}}
          ],
          "tone_feedback": "<2-3 sentences on professionalism for Kenyan corporate roles>",
          "strategic_summary": "<3-4 sentences: top priority fix and next step>",
          "keyword_gap": [
            {{"keyword": "<missing corporate term>", "why_it_matters": "<one sentence>"}},
            {{"keyword": "...", "why_it_matters": "..."}},
            {{"keyword": "...", "why_it_matters": "..."}},
            {{"keyword": "...", "why_it_matters": "..."}},
            {{"keyword": "...", "why_it_matters": "..."}}
          ],
          "kenyan_audit": "<3-4 sentences: academic vs result-oriented assessment specific to Kenyan CV culture>",
          "rewrite": {{
            "original": "<single weakest bullet in the CV>",
            "improved": "<full rewrite using Action + Problem + Result>",
            "breakdown": {{
              "action": "<strong verb used and why>",
              "problem": "<challenge or context addressed>",
              "result": "<measurable outcome>"
            }}
          }},
          "next_step": "<one specific Nairobi insider tip relevant to this candidate and role>"
        }}

        Rules:
        - keyword_gap must have EXACTLY 5 items.
        - rewrite.breakdown must have all three keys: action, problem, result.
        - All advice must be specific to THIS CV and THIS JD, not generic.
        - Output must be valid JSON parseable by Python json.loads().
        - Do NOT wrap in markdown code blocks.
    """).strip()


# ══════════════════════════════════════════════════════════════════════════════
# 3.  RESPONSE PARSER
# ══════════════════════════════════════════════════════════════════════════════

def _parse_response(raw: str) -> dict:
    """Try three strategies to extract valid JSON from the model response."""

    def _try(text: str) -> dict | None:
        try:
            data = json.loads(text)
            if {"weaknesses", "keyword_gap", "kenyan_audit",
                "rewrite", "next_step"}.issubset(data.keys()):
                return _coerce_types(data)
        except (json.JSONDecodeError, AttributeError):
            pass
        return None

    # Strategy 1: direct parse
    if r := _try(raw):
        return r
    # Strategy 2: strip markdown fence
    if m := re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL):
        if r := _try(m.group(1)):
            return r
    # Strategy 3: find first { ... } block
    if m := re.search(r"\{.*\}", raw, re.DOTALL):
        if r := _try(m.group(0)):
            return r

    logger.error("Response unparseable. Raw excerpt: %s", raw[:500])
    return dict(_EMPTY_RESULT)


def _coerce_types(data: dict) -> dict:
    """Enforce correct types on every field."""
    # weaknesses
    if not isinstance(data.get("weaknesses"), list):
        data["weaknesses"] = []

    # bullet_rewrites
    if not isinstance(data.get("bullet_rewrites"), list):
        data["bullet_rewrites"] = []
    else:
        data["bullet_rewrites"] = [
            {
                "original": str(item.get("original", "")),
                "improved": str(item.get("improved", "")),
                "reason":   str(item.get("reason", "")),
            }
            for item in data["bullet_rewrites"] if isinstance(item, dict)
        ]

    # strings
    data["tone_feedback"]     = str(data.get("tone_feedback", ""))
    data["strategic_summary"] = str(data.get("strategic_summary", ""))
    data["kenyan_audit"]      = str(data.get("kenyan_audit", ""))
    data["next_step"]         = str(data.get("next_step", ""))

    # keyword_gap
    if not isinstance(data.get("keyword_gap"), list):
        data["keyword_gap"] = []
    else:
        data["keyword_gap"] = [
            {
                "keyword":        str(item.get("keyword", "")),
                "why_it_matters": str(item.get("why_it_matters", "")),
            }
            for item in data["keyword_gap"] if isinstance(item, dict)
        ]

    # rewrite
    rewrite = data.get("rewrite", {})
    if not isinstance(rewrite, dict):
        rewrite = {}
    breakdown = rewrite.get("breakdown", {})
    if not isinstance(breakdown, dict):
        breakdown = {}
    data["rewrite"] = {
        "original": str(rewrite.get("original", "")),
        "improved": str(rewrite.get("improved", "")),
        "breakdown": {
            "action":  str(breakdown.get("action", "")),
            "problem": str(breakdown.get("problem", "")),
            "result":  str(breakdown.get("result", "")),
        },
    }

    return data


# ══════════════════════════════════════════════════════════════════════════════
# 4.  GEMINI CALLER
# ══════════════════════════════════════════════════════════════════════════════

def _call_gemini(prompt: str) -> str:
    """Call Gemini API. Raises RuntimeError on any failure."""
    if not _GENAI_AVAILABLE:
        raise RuntimeError("google-genai SDK not installed.")
    if not _GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set.")

    client = genai.Client(api_key=_GEMINI_API_KEY)
    response = client.models.generate_content(
        model=_GEMINI_MODEL,
        contents=prompt,
        config=genai_types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3,
            max_output_tokens=2048,
        ),
    )
    return response.text


# ══════════════════════════════════════════════════════════════════════════════
# 5.  OLLAMA CALLER
# ══════════════════════════════════════════════════════════════════════════════

def _is_ollama_running() -> bool:
    """Check if Ollama server is reachable."""
    try:
        req = urllib.request.urlopen(
            f"{_OLLAMA_BASE_URL}/api/tags", timeout=3
        )
        return req.status == 200
    except Exception:
        return False


def _call_ollama(prompt: str) -> str:
    """
    Call local Ollama server using stdlib urllib — no extra dependencies.

    Uses /api/generate with format='json' to encourage structured output.
    """
    if not _is_ollama_running():
        raise RuntimeError(
            f"Ollama not running at {_OLLAMA_BASE_URL}. "
            "Start it with: ollama serve"
        )

    payload = json.dumps({
        "model":  _OLLAMA_MODEL,
        "prompt": prompt,
        "format": "json",   # tells Ollama to constrain output to JSON
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 2048,
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{_OLLAMA_BASE_URL}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=_OLLAMA_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body.get("response", "")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Ollama request failed: {exc}") from exc


# ══════════════════════════════════════════════════════════════════════════════
# 6.  PUBLIC API
# ══════════════════════════════════════════════════════════════════════════════

def run_llm_analysis(
    cv_text: str,
    jd_text: str,
    scores: dict | None = None,
) -> dict:
    """
    Analyse a CV using LLMs with automatic fallback:

      1. Try Gemini  → fast, high quality
      2. Try Ollama  → free, local, no quota
      3. Return empty stubs if both fail

    Never raises — all failures are logged and return _EMPTY_RESULT.
    """
    if scores is None:
        scores = {}

    if not cv_text.strip() and not jd_text.strip():
        logger.warning("LLM analysis skipped: both inputs are empty.")
        return dict(_EMPTY_RESULT)

    prompt = _build_prompt(cv_text, jd_text, scores)

    # ── Attempt 1: Gemini ─────────────────────────────────────────────────
    if _GENAI_AVAILABLE and _GEMINI_API_KEY:
        try:
            logger.info("Trying Gemini (%s)…", _GEMINI_MODEL)
            raw = _call_gemini(prompt)
            result = _parse_response(raw)
            if result.get("keyword_gap") or result.get("kenyan_audit"):
                logger.info("Gemini succeeded.")
                return result
            else:
                logger.warning("Gemini returned empty fields — falling back to Ollama.")
        except Exception as exc:
            logger.warning("Gemini failed (%s) — falling back to Ollama.", exc)
    else:
        logger.info("Gemini skipped (no key or SDK). Trying Ollama…")

    # ── Attempt 2: Ollama ─────────────────────────────────────────────────
    try:
        logger.info("Trying Ollama (%s)…", _OLLAMA_MODEL)
        raw = _call_ollama(prompt)

    

        result = _parse_response(raw)
        if result.get("keyword_gap") or result.get("kenyan_audit"):
            logger.info("Ollama succeeded.")
            return result
        else:
            logger.warning("Ollama returned empty fields.")
    except Exception as exc:
        logger.error("Ollama failed: %s", exc)

    # ── Both failed ───────────────────────────────────────────────────────
    logger.error("Both Gemini and Ollama failed. Returning empty analysis.")
    return dict(_EMPTY_RESULT)