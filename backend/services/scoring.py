"""
services/scoring.py
═══════════════════
Rule-based CV scoring engine for Kenyan banking & consulting roles.

Architecture
────────────
Four independent scoring dimensions, each returning 0–100, combined
into a weighted composite cv_score:

  ┌─────────────────────────┬────────┐
  │ Dimension               │ Weight │
  ├─────────────────────────┼────────┤
  │ keyword_match_score     │  40 %  │
  │ impact_score            │  30 %  │
  │ action_verb_score       │  20 %  │
  │ structure_score         │  10 %  │
  └─────────────────────────┴────────┘

NLP strategy
────────────
Pure-Python token-frequency analysis with TF-IDF-style weighting —
zero extra runtime dependencies.

spaCy drop-in:  Set USE_SPACY = True and install en_core_web_sm.
  _nlp_tokenize() will then use spaCy's lemmatiser + POS filter for
  a quality upgrade with no API changes.
"""

from __future__ import annotations

import math
import re
import string
from collections import Counter
from dataclasses import dataclass, field, asdict


# ── Optional spaCy ────────────────────────────────────────────────────────────
USE_SPACY = False   # flip to True once spaCy + model are installed
_nlp = None

if USE_SPACY:
    try:
        import spacy
        _nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])
    except (ImportError, OSError):
        USE_SPACY = False   # graceful degradation


# ══════════════════════════════════════════════════════════════════════════════
# 1.  DOMAIN VOCABULARY
# ══════════════════════════════════════════════════════════════════════════════

_STOPWORDS: frozenset[str] = frozenset({
    # English function words
    "the", "and", "or", "a", "an", "in", "of", "for", "to", "with",
    "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "do", "does", "did", "will", "would", "shall", "should",
    "may", "might", "can", "could", "not", "this", "that", "it", "its",
    "we", "our", "you", "your", "they", "their", "as", "at", "by",
    "from", "on", "up", "about", "into", "through", "during", "before",
    "after", "above", "below", "between", "out", "off", "over", "under",
    "again", "further", "then", "once", "here", "there", "when", "where",
    "why", "how", "all", "both", "each", "few", "more", "most", "other",
    "some", "such", "no", "nor", "so", "yet", "also", "just", "than",
    "i", "me", "my", "myself", "he", "him", "his", "she", "her", "hers",
    "who", "whom", "whose", "which", "what", "if", "while", "although",
    "because", "since", "until", "unless", "however", "therefore",
    "thus", "hence", "including", "include", "includes", "included",
    "use", "used", "using", "able", "ability", "across", "work", "works",
    "worked", "working", "within", "without", "per", "etc", "eg", "ie",
    # Swahili function words common in Kenyan professional writing
    "na", "ya", "wa", "kwa", "ni", "katika",
})

# Strong action verbs — Kenyan banking & consulting context
_ACTION_VERBS: frozenset[str] = frozenset({
    # Leadership & management
    "led", "managed", "directed", "oversaw", "supervised", "chaired",
    "headed", "governed", "coordinated", "mentored", "coached", "guided",
    "delegated", "mobilised", "mobilized",
    # Analysis & strategy
    "analyzed", "analysed", "assessed", "evaluated", "forecasted",
    "modelled", "modeled", "researched", "investigated", "benchmarked",
    "identified", "diagnosed", "mapped", "audited", "reviewed",
    # Delivery & execution
    "implemented", "executed", "delivered", "launched", "deployed",
    "established", "initiated", "developed", "designed", "built",
    "engineered", "created", "produced", "piloted",
    # Growth & impact
    "increased", "grew", "expanded", "improved", "enhanced", "optimised",
    "optimized", "accelerated", "maximised", "maximized", "scaled",
    "strengthened", "boosted", "elevated", "generated", "drove",
    # Savings & efficiency
    "reduced", "cut", "minimised", "minimized", "streamlined",
    "restructured", "consolidated", "automated", "digitised", "digitized",
    # Stakeholder & commercial
    "negotiated", "secured", "acquired", "partnered", "collaborated",
    "liaised", "facilitated", "presented", "pitched", "advised",
    "consulted", "recommended", "resolved", "mitigated", "championed",
    "spearheaded", "pioneered", "transformed", "trained",
    # Finance specific
    "reconciled", "budgeted", "disbursed", "underwritten", "appraised",
    "recovered",
})

# Regex patterns that indicate quantified, evidence-backed achievements
_QUANTIFIED_PATTERNS: list[re.Pattern] = [
    re.compile(r"\b\d+[\.,]?\d*\s*%"),                                  # 20%, 1.5%
    re.compile(r"kes\s*[\d,\.]+", re.IGNORECASE),                       # KES 500,000
    re.compile(r"ksh\.?\s*[\d,\.]+", re.IGNORECASE),                    # KSh 1.2M
    re.compile(r"usd\s*[\d,\.]+", re.IGNORECASE),                       # USD 50,000
    re.compile(r"\b\d+[\.,]?\d*\s*(million|billion|m|bn)\b", re.IGNORECASE),
    re.compile(r"\b(increased|reduced|grew|saved|generated|cut)"
               r"\s+\w+\s+by\s+\d", re.IGNORECASE),
    re.compile(r"\b\d{1,3}(?:,\d{3})+\b"),                             # 1,000,000
    re.compile(r"\b\d+\+?\s*(clients|customers|users|accounts"
               r"|staff|employees|branches|projects|teams)\b", re.IGNORECASE),
    re.compile(r"(#\d+|number\s+\d+|top\s+\d+)", re.IGNORECASE),
]

# Section headings expected in a well-structured CV
_STRUCTURE_SECTIONS: list[re.Pattern] = [
    re.compile(r"\b(education|academic|qualifications?)\b", re.IGNORECASE),
    re.compile(r"\b(experience|employment|work\s+history|career)\b", re.IGNORECASE),
    re.compile(r"\b(skills?|competenc|expertise|proficienc)\b", re.IGNORECASE),
    re.compile(r"\b(achievements?|accomplishments?|highlights?)\b", re.IGNORECASE),
    re.compile(r"\b(certifications?|licen[cs]es?|professional\s+development)\b", re.IGNORECASE),
    re.compile(r"\b(summary|profile|objective|about\s+me)\b", re.IGNORECASE),
    re.compile(r"\b(references?|referees?)\b", re.IGNORECASE),
    re.compile(r"\b(projects?|portfolio)\b", re.IGNORECASE),
]

# Calibration: number of hits that earns a perfect sub-score
_ACTION_VERB_BENCHMARK = 12
_IMPACT_BENCHMARK      = 6
_STRUCTURE_TOTAL       = len(_STRUCTURE_SECTIONS)

# Composite weights (must sum to 1.0)
WEIGHTS: dict[str, float] = {
    "keyword":     0.40,
    "impact":      0.30,
    "action_verb": 0.20,
    "structure":   0.10,
}


# ══════════════════════════════════════════════════════════════════════════════
# 2.  RESULT DATACLASS
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ScoreResult:
    """
    Fully structured result from compute_scores().
    All sub-scores are 0–100 integers.
    """
    # Composite
    cv_score:             int   = 0
    # Dimensions
    keyword_match_score:  int   = 0
    impact_score:         int   = 0
    action_verb_score:    int   = 0
    structure_score:      int   = 0
    # Keyword detail
    keyword_match_pct:    float = 0.0
    matched_keywords:     list  = field(default_factory=list)
    missing_keywords:     list  = field(default_factory=list)
    jd_keywords:          list  = field(default_factory=list)
    # Impact detail
    quantified_hits:      list  = field(default_factory=list)
    # Action verb detail
    found_action_verbs:   list  = field(default_factory=list)
    action_verb_count:    int   = 0
    # Structure detail
    found_sections:       list  = field(default_factory=list)
    structure_sections_found: int = 0
    # Applied weights (informational)
    weights:              dict  = field(default_factory=lambda: dict(WEIGHTS))

    def to_dict(self) -> dict:
        return asdict(self)


# ══════════════════════════════════════════════════════════════════════════════
# 3.  TOKENISATION LAYER
# ══════════════════════════════════════════════════════════════════════════════

def _spacy_tokenize(text: str) -> list[str]:
    """Lemmatised, POS-filtered tokenisation — active when USE_SPACY=True."""
    doc = _nlp(text[:1_000_000])
    return [
        token.lemma_.lower()
        for token in doc
        if not token.is_stop
        and not token.is_punct
        and not token.is_space
        and token.pos_ in {"NOUN", "PROPN", "VERB", "ADJ"}
        and len(token.lemma_) >= 2
    ]


def _simple_tokenize(text: str) -> list[str]:
    """
    Pure-Python tokeniser: lowercase → strip punctuation → filter stopwords.
    Used when spaCy is unavailable.
    """
    text = text.lower()
    text = text.translate(str.maketrans(string.punctuation, " " * len(string.punctuation)))
    return [
        w for w in text.split()
        if len(w) >= 2 and w not in _STOPWORDS and not w.isdigit()
    ]


def _tokenize(text: str) -> list[str]:
    """Dispatch to spaCy or simple tokeniser based on USE_SPACY."""
    if USE_SPACY and _nlp is not None:
        return _spacy_tokenize(text)
    return _simple_tokenize(text)


# ══════════════════════════════════════════════════════════════════════════════
# 4.  KEYWORD EXTRACTION  (TF-IDF-style)
# ══════════════════════════════════════════════════════════════════════════════

def _tfidf_score(token: str, doc_freq: Counter, total_tokens: int,
                 corpus_size: int = 2, doc_count: int = 1) -> float:
    """
    Compute smooth TF-IDF (scikit-learn variant) for a single token.

    TF  = count / total_tokens
    IDF = log((1 + corpus_size) / (1 + doc_count)) + 1
    """
    tf = doc_freq[token] / max(total_tokens, 1)
    idf = math.log((1 + corpus_size) / (1 + doc_count)) + 1
    return tf * idf


def extract_keywords(text: str, top_n: int = 40) -> list[str]:
    """
    Return the top-N most significant terms from text using TF-IDF scoring.

    Args:
        text:  Clean input text (CV or JD).
        top_n: Maximum keywords to return.

    Returns:
        List of keyword strings, most significant first.
    """
    tokens = _tokenize(text)
    if not tokens:
        return []

    freq = Counter(tokens)
    total = len(tokens)
    scored = {tok: _tfidf_score(tok, freq, total) for tok in freq}
    return sorted(scored, key=scored.__getitem__, reverse=True)[:top_n]


# ══════════════════════════════════════════════════════════════════════════════
# 5.  DIMENSION SCORERS
# ══════════════════════════════════════════════════════════════════════════════

def _score_keyword_match(cv_text: str, jd_text: str) -> dict:
    """
    Measure coverage of JD vocabulary inside the CV.

    Extracts top-40 JD keywords then checks each against the full CV
    token set (not just CV top-N, to avoid penalising single-mention terms).

    Score = matched / total_jd_keywords * 100, capped at 100.
    """
    jd_keywords = extract_keywords(jd_text, top_n=40)
    cv_tokens   = set(_tokenize(cv_text))

    matched = [kw for kw in jd_keywords if kw in cv_tokens]
    missing = [kw for kw in jd_keywords if kw not in cv_tokens]
    pct     = (len(matched) / len(jd_keywords) * 100) if jd_keywords else 0.0

    return {
        "keyword_match_score": min(100, round(pct)),
        "keyword_match_pct":   round(pct, 1),
        "matched_keywords":    matched,
        "missing_keywords":    missing,
        "jd_keywords":         jd_keywords,
    }


def _score_impact(cv_text: str) -> dict:
    """
    Detect numeric / monetary evidence of impact.

    Each pattern in _QUANTIFIED_PATTERNS is searched over the CV text.
    Unique matches are collected. Score scales linearly up to
    _IMPACT_BENCHMARK distinct hits.

    Example matches: '35%', 'KES 2M', 'managed 50 staff'.
    """
    hits:  list[str] = []
    seen:  set[str]  = set()

    for pattern in _QUANTIFIED_PATTERNS:
        for match in pattern.finditer(cv_text):
            snippet    = match.group(0).strip()
            normalised = snippet.lower()
            if normalised not in seen:
                seen.add(normalised)
                hits.append(snippet)

    score = min(100, round((len(hits) / _IMPACT_BENCHMARK) * 100))
    return {
        "impact_score":    score,
        "quantified_hits": hits,
    }


def _score_action_verbs(cv_text: str) -> dict:
    """
    Detect strong action verbs in the CV.

    Matching is inflection-aware: common suffixes (-ing, -ed, -s, -es,
    -ised/-ized) are stripped so 'implementing' matches 'implement'.
    This avoids a full morphological analyser.

    Score = min(100, distinct_verbs_found / _ACTION_VERB_BENCHMARK * 100).
    """
    cv_tokens: set[str] = set(_tokenize(cv_text))

    # Expand with suffix-stripped variants
    expanded: set[str] = set(cv_tokens)
    for tok in cv_tokens:
        for suffix, replacement in [
            ("ing", ""), ("ing", "e"),
            ("ed",  ""), ("ed",  "e"),
            ("s",   ""), ("es",  ""),
            ("ised", "ise"), ("ized", "ize"),
            ("ised", ""),    ("ized", ""),
        ]:
            if tok.endswith(suffix) and len(tok) - len(suffix) >= 3:
                expanded.add(tok[: -len(suffix)] + replacement)

    found = sorted(_ACTION_VERBS & expanded)
    score = min(100, round((len(found) / _ACTION_VERB_BENCHMARK) * 100))

    return {
        "action_verb_score":  score,
        "found_action_verbs": found,
        "action_verb_count":  len(found),
    }


def _score_structure(cv_text: str) -> dict:
    """
    Check whether the CV contains standard professional sections.

    Each section pattern in _STRUCTURE_SECTIONS is searched. Presence of
    all expected sections → 100; missing sections reduce the score
    proportionally.
    """
    found: list[str] = []
    for pattern in _STRUCTURE_SECTIONS:
        match = pattern.search(cv_text)
        if match:
            found.append(match.group(0).strip().title())

    score = min(100, round((len(found) / _STRUCTURE_TOTAL) * 100))
    return {
        "structure_score":          score,
        "found_sections":           found,
        "structure_sections_found": len(found),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 6.  PUBLIC API
# ══════════════════════════════════════════════════════════════════════════════

def compute_scores(cv_text: str, jd_text: str) -> dict:
    """
    Compute all scoring dimensions and return a unified result dictionary.

    This is the single public entry point called by routes/analyze.py.

    Args:
        cv_text: Cleaned CV plain text (output of text_cleaner.clean_text).
        jd_text: Cleaned job description plain text.

    Returns:
        Flat dict (see ScoreResult for full schema). Key fields:
          cv_score            — 0-100 weighted composite
          keyword_match_score — 0-100
          impact_score        — 0-100
          action_verb_score   — 0-100
          structure_score     — 0-100
          missing_keywords    — list[str]
          found_action_verbs  — list[str]
          quantified_hits     — list[str]
          weights             — dict (applied weight map)

    Raises:
        ValueError: If both inputs are empty strings.
    """
    if not cv_text and not jd_text:
        raise ValueError("Both cv_text and jd_text are empty — nothing to score.")

    kw    = _score_keyword_match(cv_text, jd_text)
    imp   = _score_impact(cv_text)
    av    = _score_action_verbs(cv_text)
    struc = _score_structure(cv_text)

    cv_score = round(
        kw["keyword_match_score"]  * WEIGHTS["keyword"]
        + imp["impact_score"]      * WEIGHTS["impact"]
        + av["action_verb_score"]  * WEIGHTS["action_verb"]
        + struc["structure_score"] * WEIGHTS["structure"]
    )

    result = ScoreResult(
        cv_score                 = cv_score,
        keyword_match_score      = kw["keyword_match_score"],
        impact_score             = imp["impact_score"],
        action_verb_score        = av["action_verb_score"],
        structure_score          = struc["structure_score"],
        keyword_match_pct        = kw["keyword_match_pct"],
        matched_keywords         = kw["matched_keywords"],
        missing_keywords         = kw["missing_keywords"],
        jd_keywords              = kw["jd_keywords"],
        quantified_hits          = imp["quantified_hits"],
        found_action_verbs       = av["found_action_verbs"],
        action_verb_count        = av["action_verb_count"],
        found_sections           = struc["found_sections"],
        structure_sections_found = struc["structure_sections_found"],
        weights                  = dict(WEIGHTS),
    )

    return result.to_dict()