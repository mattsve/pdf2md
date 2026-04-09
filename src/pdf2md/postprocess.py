from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from pdf2md.ocr import PageResult

# Matches: ![alt](data:mime;base64,...) OR ![alt](some-image-id)
_IMAGE_RE = re.compile(
    r"!\[(?P<alt>[^\]]*)\]\((?P<src>data:[^)]+|[^)]+)\)"
)


def _most_common(values: list[str | None]) -> str | None:
    """Return the most frequently occurring non-empty string, or None."""
    counts = Counter(v for v in values if v)
    return counts.most_common(1)[0][0] if counts else None


def combine_pages(pages: list[PageResult]) -> str:
    sorted_pages = sorted(pages, key=lambda p: p.index)

    # Pick the most common header/footer across all pages (deduplicated)
    header = _most_common([p.header for p in sorted_pages])
    footer = _most_common([p.footer for p in sorted_pages])

    parts = []
    for page in sorted_pages:
        parts.append(page.markdown)

    body = "\n\n".join(parts)

    sections = []
    if header:
        sections.append(header)
    sections.append(body)
    if footer:
        sections.append(footer)
    return "\n\n".join(sections)


def rewrite_image_refs(
    markdown: str,
    id_to_path: dict[str, Path],
    md_output_path: Path,
) -> str:
    md_dir = md_output_path.parent

    def replacer(m: re.Match) -> str:
        alt = m.group("alt")
        src = m.group("src")

        # Mistral embeds the image id as the alt text (e.g. "img-0.jpeg"), so try alt first.
        # Fall back to src for non-data-URI references where alt differs from the id.
        saved_path = id_to_path.get(alt) or id_to_path.get(src)
        if saved_path is None:
            # Leave unchanged (data-URI stays inline if no match)
            return m.group(0)

        try:
            rel = saved_path.relative_to(md_dir)
        except ValueError:
            rel = saved_path  # fallback to absolute if not relative
        return f"![{alt}]({rel.as_posix()})"

    return _IMAGE_RE.sub(replacer, markdown)


def write_markdown(content: str, output_path: Path) -> None:
    output_path.write_text(content, encoding="utf-8")
