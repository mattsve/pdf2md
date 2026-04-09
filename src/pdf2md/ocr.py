from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from mistralai.client import Mistral
from mistralai.client.models import DocumentURLChunk, OCRResponse

logger = logging.getLogger(__name__)


@dataclass
class ImageData:
    id: str
    base64_data: str
    mime_type: str


@dataclass
class PageResult:
    index: int
    markdown: str
    images: list[ImageData] = field(default_factory=list)
    header: str | None = None
    footer: str | None = None


def build_client(api_key: str) -> Mistral:
    return Mistral(api_key=api_key)


def upload_pdf(client: Mistral, pdf_path: Path) -> tuple[str, str]:
    """Upload PDF, return (file_id, signed_url). Caller should delete file_id when done."""
    logger.info("Uploading %s to Mistral...", pdf_path.name)
    with pdf_path.open("rb") as f:
        uploaded = client.files.upload(
            file={"file_name": pdf_path.name, "content": f},
            purpose="ocr",
        )
    file_id = uploaded.id
    logger.debug("Uploaded file id: %s", file_id)

    signed = client.files.get_signed_url(file_id=file_id, expiry=1)
    return file_id, signed.url


def run_ocr(client: Mistral, signed_url: str) -> OCRResponse:
    logger.info("Running OCR...")
    response = client.ocr.process(
        model="mistral-ocr-latest",
        document=DocumentURLChunk(document_url=signed_url),
        include_image_base64=True,
        extract_header=True,
        extract_footer=True,
    )
    logger.info("OCR complete: %d page(s)", len(response.pages))
    return response


def extract_pages(response: OCRResponse) -> list[PageResult]:
    results = []
    for page in response.pages:
        images = []
        for img in page.images or []:
            raw = img.image_base64 or ""
            # Preserve mime type from data-URI prefix; fall back to id extension
            if raw.startswith("data:"):
                header_part, raw = raw.split(",", 1)
                mime = header_part[5:].split(";")[0]  # skip "data:" prefix
            else:
                ext = Path(img.id).suffix.lstrip(".").lower() or "jpeg"
                mime = f"image/{ext}"
            images.append(ImageData(id=img.id, base64_data=raw, mime_type=mime))
        header = page.header if page.header not in (None, "", "UNSET") else None
        footer = page.footer if page.footer not in (None, "", "UNSET") else None
        results.append(PageResult(
            index=page.index,
            markdown=page.markdown,
            images=images,
            header=header,
            footer=footer,
        ))
    return results
