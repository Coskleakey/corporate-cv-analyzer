"""
utils/text_cleaner.py — Text normalisation utilities.

Applied to both CV text (extracted from PDF) and job description text
before any scoring or LLM processing.

Design goals:
  • Idempotent — calling clean_text twice yields the same result.
  • Non-destructive — preserves meaningful punctuation (periods, commas).
  • Unicode-aware — handles characters common in Kenyan names and institutions.
"""

import re
import unicodedata


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def clean_text(text: str) -> str:
    """
    Full cleaning pipeline for CV or job-description text.

    Pipeline steps (order matters):
      1. Unicode normalisation (NFKC)
      2. Remove null bytes and control characters
      3. Collapse form-feeds / page-break characters to a single newline
      4. Strip leading/trailing whitespace per line
      5. Collapse runs of blank lines to a maximum of two
      6. Collapse horizontal whitespace within lines
      7. Strip leading/trailing whitespace from the whole document

    Args:
        text: Raw string from PDF extraction or user input.

    Returns:
        Cleaned, normalised string ready for analysis.
    """
    if not text or not isinstance(text, str):
        return ""

    # 1. Unicode normalisation — resolves ligatures, half-width chars, etc.
    text = unicodedata.normalize("NFKC", text)

    # 2. Remove null bytes (\x00) and non-printable control chars,
    #    but keep newlines (\n), carriage returns (\r), and tabs (\t).
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)

    # 3. Treat form-feed (page break inserted by PyMuPDF) as a newline
    text = text.replace("\f", "\n")

    # 4. Normalise Windows line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 5. Strip trailing whitespace from each line individually
    lines = [line.rstrip() for line in text.split("\n")]

    # 6. Collapse 3+ consecutive blank lines → max 2 blank lines
    #    (preserves section spacing without excessive gaps)
    text = _collapse_blank_lines(lines, max_blank=2)

    # 7. Collapse runs of spaces/tabs within each line to a single space
    text = re.sub(r"[ \t]{2,}", " ", text)

    # 8. Final strip
    return text.strip()


def normalize_whitespace(text: str) -> str:
    """
    Lightweight normalisation — collapses all whitespace to single spaces.

    Use this for keyword tokenisation or when structure is not needed.

    Args:
        text: Any string.

    Returns:
        Single-line string with all whitespace runs replaced by one space.
    """
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def remove_special_characters(text: str, keep_pattern: str = r"[^a-zA-Z0-9\s.,\-]") -> str:
    """
    Strip characters that are not alphanumeric, spaces, or basic punctuation.

    Args:
        text:         Input string.
        keep_pattern: Regex pattern of characters to REMOVE (inverted match).

    Returns:
        Cleaned string.
    """
    return re.sub(keep_pattern, "", text)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _collapse_blank_lines(lines: list[str], max_blank: int = 2) -> str:
    """
    Join lines back into a string, collapsing consecutive blank lines.

    Args:
        lines:     List of strings (one per line).
        max_blank: Maximum consecutive blank lines to allow.

    Returns:
        Re-joined text string.
    """
    result: list[str] = []
    blank_count = 0

    for line in lines:
        if line == "":
            blank_count += 1
            if blank_count <= max_blank:
                result.append(line)
        else:
            blank_count = 0
            result.append(line)

    return "\n".join(result)