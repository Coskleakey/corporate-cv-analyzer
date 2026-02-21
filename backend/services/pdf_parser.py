"""
services/pdf_parser.py — PDF text extraction using PyMuPDF (fitz).

PyMuPDF is chosen because it:
  • Handles multi-column layouts better than pdfminer for typical CVs.
  • Preserves reading order via 'text' extraction mode.
  • Is fast enough for real-time request handling.
"""

from typing import BinaryIO
import fitz  # PyMuPDF


def extract_text_from_pdf(file_stream: BinaryIO) -> str:
    """
    Extract all text content from a PDF file stream.

    Args:
        file_stream: A binary file-like object (e.g., from request.files).

    Returns:
        A single string containing all extracted text, with pages separated
        by a form-feed character ('\\f') so downstream logic can optionally
        split by page.

    Raises:
        ValueError: If the stream cannot be opened as a PDF.
        RuntimeError: If text extraction fails unexpectedly.
    """
    try:
        # Read stream bytes — fitz.open() requires bytes or a filepath
        pdf_bytes: bytes = file_stream.read()
    except Exception as exc:
        raise RuntimeError(f"Could not read file stream: {exc}") from exc

    try:
        doc: fitz.Document = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not open stream as PDF: {exc}") from exc

    pages_text: list[str] = []

    for page_num in range(len(doc)):
        page: fitz.Page = doc.load_page(page_num)

        # "text" mode returns plain text preserving reading order.
        # "blocks" mode is useful later if we need layout-aware parsing.
        page_text: str = page.get_text("text")
        pages_text.append(page_text)

    doc.close()

    # Join pages with a form-feed so callers can detect page boundaries
    return "\f".join(pages_text)


def extract_text_by_page(file_stream: BinaryIO) -> list[str]:
    """
    Extract text page-by-page, returning a list where index == page number.

    Useful for future features such as pinpointing which page a keyword
    appears on.

    Args:
        file_stream: A binary file-like object.

    Returns:
        List of strings, one per page.
    """
    pdf_bytes: bytes = file_stream.read()
    doc: fitz.Document = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages: list[str] = [doc.load_page(i).get_text("text") for i in range(len(doc))]
    doc.close()
    return pages