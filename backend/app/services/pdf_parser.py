import io

from pypdf import PdfReader

MAX_CV_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CV_TEXT_CHARS = 18_000


class PDFExtractionError(ValueError):
    """Raised when an uploaded CV PDF cannot be parsed safely."""


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract plain text from a PDF entirely in memory (never written to disk)."""
    if not pdf_bytes:
        raise PDFExtractionError("Uploaded PDF file is empty.")
    if len(pdf_bytes) > MAX_CV_FILE_BYTES:
        raise PDFExtractionError("PDF exceeds the maximum allowed size of 5 MB.")
    if not pdf_bytes.lstrip().startswith(b"%PDF"):
        raise PDFExtractionError("Invalid file format. Please upload a valid PDF document.")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise PDFExtractionError(f"Could not read PDF content: {exc}") from exc

    full_text = "\n".join(part.strip() for part in pages_text if part.strip()).strip()
    if len(full_text) < 30:
        raise PDFExtractionError(
            "Could not extract enough readable text from the PDF. "
            "Ensure the CV is text-based (not a scanned image)."
        )

    return full_text[:MAX_CV_TEXT_CHARS]
