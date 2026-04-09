from __future__ import annotations

import base64
import logging
from pathlib import Path

from pdf2md.ocr import ImageData, PageResult

logger = logging.getLogger(__name__)


def decode_base64_image(data: ImageData) -> bytes:
    return base64.b64decode(data.base64_data)


def save_images(
    pages: list[PageResult],
    output_dir: Path,
    stem: str,
) -> dict[str, Path]:
    """Decode and save all images. Returns mapping of image id -> saved Path."""
    id_to_path: dict[str, Path] = {}
    for page in pages:
        for seq, img in enumerate(page.images):
            ext = Path(img.id).suffix or ".jpeg"
            filename = f"{stem}-img-{page.index}-{seq}{ext}"
            dest = output_dir / filename
            try:
                if img.id in id_to_path:
                    logger.warning("Duplicate image id %s; keeping first occurrence", img.id)
                    continue
                raw_bytes = decode_base64_image(img)
                dest.write_bytes(raw_bytes)
                id_to_path[img.id] = dest
                logger.debug("Saved image %s -> %s", img.id, dest)
            except Exception as exc:
                logger.warning("Failed to save image %s: %s", img.id, exc)
    return id_to_path
