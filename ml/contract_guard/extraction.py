"""
Honest Document Text Extraction for SyncMate Contract Guard.
Pipeline:
  - Plain text (.txt, .md)
  - DOCX (.docx via python-docx)
  - PDF (.pdf via pypdf text layer -> OCR fallback via pdf2image + pytesseract)
  - Images (.png, .jpg, .jpeg, .webp, .bmp, .tiff via Pillow + pytesseract)

NEVER substitutes sample/fallback text when extraction fails.
Raises ExtractionError so the API returns HTTP 422 with a clear explanation.
"""

import io
import os
import re
from typing import Tuple

import pypdf
from PIL import Image

try:
    import docx
except ImportError:
    docx = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

try:
    from pdf2image import convert_from_bytes
except ImportError:
    convert_from_bytes = None


class ExtractionError(Exception):
    """Raised when uploaded file cannot be read or contains no extractable text."""


def _compute_ocr_quality(text: str) -> float:
    if not text or not text.strip():
        return 0.0
    total = len(text.strip())
    alnum = sum(1 for ch in text if ch.isalnum() or ch.isspace())
    words = [w for w in re.split(r"\s+", text.strip()) if len(w) >= 2]
    alpha_ratio = alnum / max(total, 1)
    if len(words) < 5:
        return round(alpha_ratio * 0.4, 2)
    return round(min(1.0, alpha_ratio), 2)


def _ocr_pil_image(img: Image.Image) -> str:
    if pytesseract is None:
        raise ExtractionError(
            "OCR support (pytesseract) is not installed on the server. "
            "Please upload a text-selectable PDF, DOCX, or TXT file."
        )
    try:
        return pytesseract.image_to_string(img)
    except Exception as e:
        raise ExtractionError(
            f"OCR engine (Tesseract) could not process the scanned document/image: {e}. "
            "Ensure Tesseract is installed on the host or upload a text-selectable PDF/DOCX."
        ) from e


def extract_text_from_bytes(file_bytes: bytes, file_name: str = "") -> Tuple[str, float, str]:
    """
    Returns (extracted_text, ocr_quality_score_0_to_1, extraction_method).
    Raises ExtractionError if unreadable or empty.
    """
    if not file_bytes:
        raise ExtractionError("Uploaded file is empty (0 bytes).")

    ext = os.path.splitext(file_name or "")[1].lower()

    # 1. Image files
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"):
        try:
            img = Image.open(io.BytesIO(file_bytes))
            text = _ocr_pil_image(img)
        except ExtractionError:
            raise
        except Exception as e:
            raise ExtractionError(f"Could not decode image file '{file_name}': {e}") from e
        if len(text.strip()) < 15:
            raise ExtractionError("No readable text could be extracted from the uploaded image.")
        return text.strip(), _compute_ocr_quality(text), "image_ocr"

    # 2. DOCX files
    if ext == ".docx":
        if docx is None:
            raise ExtractionError("DOCX parser (python-docx) is not installed.")
        try:
            document = docx.Document(io.BytesIO(file_bytes))
            parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
            for tbl in document.tables:
                for row in tbl.rows:
                    row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_txt:
                        parts.append(row_txt)
            text = "\n".join(parts)
        except Exception as e:
            raise ExtractionError(f"Could not parse DOCX file '{file_name}': {e}") from e
        if len(text.strip()) < 15:
            raise ExtractionError("Uploaded DOCX file contains no readable text.")
        return text.strip(), 1.0, "docx"

    # 3. PDF files (text layer -> OCR fallback)
    is_pdf = ext == ".pdf" or file_bytes[:4] == b"%PDF"
    if is_pdf:
        text_layer = ""
        try:
            reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            pages_txt = []
            for page in reader.pages:
                pt = page.extract_text() or ""
                if pt.strip():
                    pages_txt.append(pt.strip())
            text_layer = "\n".join(pages_txt).strip()
        except Exception as e:
            if convert_from_bytes is None:
                raise ExtractionError(f"Could not read PDF file '{file_name}': {e}") from e

        # Check if text layer has real content (>= 30 alphanumeric characters)
        if sum(1 for c in text_layer if c.isalnum()) >= 30:
            return text_layer, 1.0, "pdf_text_layer"

        # Fallback to OCR for scanned PDFs
        if convert_from_bytes is None:
            raise ExtractionError(
                "PDF appears to be a scanned image and pdf2image/Poppler is not available for OCR."
            )
        try:
            images = convert_from_bytes(file_bytes)
        except Exception as e:
            raise ExtractionError(
                f"Scanned PDF requires Poppler (pdftoppm) + Tesseract for OCR: {e}"
            ) from e

        ocr_pages = [_ocr_pil_image(im) for im in images]
        ocr_text = "\n".join(p.strip() for p in ocr_pages if p.strip()).strip()
        if len(ocr_text) < 15:
            raise ExtractionError("Scanned PDF yielded no readable text after OCR.")
        return ocr_text, _compute_ocr_quality(ocr_text), "pdf_ocr"

    # 4. Plain text / fallback UTF-8
    try:
        decoded = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            decoded = file_bytes.decode("latin-1")
        except Exception as e:
            raise ExtractionError(f"Unsupported or unreadable binary file '{file_name}'.") from e

    # Reject binary garbage disguised as text
    printable_ratio = sum(1 for ch in decoded if ch.isprintable() or ch.isspace()) / max(len(decoded), 1)
    if printable_ratio < 0.75 or len(decoded.strip()) < 15:
        raise ExtractionError(f"File '{file_name}' contains unreadable or insufficient text.")

    return decoded.strip(), 1.0, "plain_text"

