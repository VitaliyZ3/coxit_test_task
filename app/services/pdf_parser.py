import base64
import io
import logging

import fitz
import pymupdf4llm
from PIL import Image

logger = logging.getLogger(__name__)

MIN_IMAGE_SIZE = 150  # pixels – skip tiny icons / decorative elements
MAX_IMAGES = 20  # cap images sent to the LLM per document


def extract_text_as_markdown(pdf_path: str) -> str:
    """Extract PDF content as Markdown, preserving table structure."""
    md_text = pymupdf4llm.to_markdown(pdf_path)
    return md_text


def extract_images(pdf_path: str) -> list[dict]:
    """Extract significant images from the PDF and return as base64-encoded PNGs."""
    images: list[dict] = []
    doc = fitz.open(pdf_path)
    try:
        for page_num in range(len(doc)):
            if len(images) >= MAX_IMAGES:
                break
            page = doc[page_num]
            image_list = page.get_images(full=True)
            for img_info in image_list:
                if len(images) >= MAX_IMAGES:
                    break
                xref = img_info[0]
                try:
                    base_image = doc.extract_image(xref)
                    img_bytes = base_image["image"]
                    img = Image.open(io.BytesIO(img_bytes))
                    w, h = img.size
                    if w < MIN_IMAGE_SIZE or h < MIN_IMAGE_SIZE:
                        continue
                    # Convert to PNG for consistency
                    buf = io.BytesIO()
                    img.convert("RGB").save(buf, format="PNG")
                    b64 = base64.b64encode(buf.getvalue()).decode()
                    images.append(
                        {
                            "page": page_num + 1,
                            "base64": b64,
                            "width": w,
                            "height": h,
                        }
                    )
                except Exception:
                    logger.debug(
                        "Skipping unreadable image xref=%s on page %d",
                        xref,
                        page_num + 1,
                    )
    finally:
        doc.close()
    return images


def get_page_count(pdf_path: str) -> int:
    doc = fitz.open(pdf_path)
    count = len(doc)
    doc.close()
    return count
