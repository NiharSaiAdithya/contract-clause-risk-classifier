from pathlib import Path

import docx
import fitz  # PyMuPDF
import pytesseract

TESSERACT_DEFAULT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESSERACT_DEFAULT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_DEFAULT_PATH

# Below this many characters of native text, treat a PDF page as a scanned image and OCR it.
OCR_FALLBACK_THRESHOLD = 20


def extract_text_from_pdf(path: str) -> str:
    pages = []
    with fitz.open(path) as document:
        for page in document:
            text = page.get_text().strip()
            if len(text) < OCR_FALLBACK_THRESHOLD:
                pixmap = page.get_pixmap(dpi=300)
                image_bytes = pixmap.tobytes("png")
                text = pytesseract.image_to_string(_png_bytes_to_image(image_bytes)).strip()
            pages.append(text)
    return "\n\n".join(pages)


def extract_text_from_docx(path: str) -> str:
    document = docx.Document(path)
    return "\n\n".join(p.text for p in document.paragraphs if p.text.strip())


def _png_bytes_to_image(image_bytes: bytes):
    from io import BytesIO

    from PIL import Image

    return Image.open(BytesIO(image_bytes))


def extract_text(path: str, original_format: str) -> str:
    if original_format == "pdf":
        return extract_text_from_pdf(path)
    if original_format == "docx":
        return extract_text_from_docx(path)
    raise ValueError(f"Unsupported format: {original_format}")
