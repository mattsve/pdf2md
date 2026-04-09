from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from mistralai.client.errors import SDKError

from pdf2md.images import save_images
from pdf2md.ocr import build_client, extract_pages, run_ocr, upload_pdf
from pdf2md.postprocess import combine_pages, rewrite_image_refs, write_markdown

logger = logging.getLogger(__name__)

SIZE_LIMIT_BYTES = 50 * 1024 * 1024  # 50 MB


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pdf2md",
        description="Convert a PDF file to Markdown using Mistral AI OCR.",
    )
    p.add_argument("pdf_path", metavar="PDF_PATH", type=Path, help="Input PDF file")
    p.add_argument(
        "-o", "--output-dir",
        metavar="DIR",
        type=Path,
        default=None,
        help="Output directory (default: same directory as PDF_PATH)",
    )
    p.add_argument(
        "--no-images",
        action="store_true",
        help="Skip image extraction; keep inline base64 in Markdown",
    )
    p.add_argument(
        "--api-key",
        metavar="KEY",
        default=None,
        help="Mistral API key (overrides MISTRAL_API_KEY env var)",
    )
    p.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return p


def _get_api_key(cli_key: str | None) -> str:
    load_dotenv()
    key = (cli_key or os.environ.get("MISTRAL_API_KEY", "")).strip()
    if not key:
        print(
            "Error: MISTRAL_API_KEY is not set. "
            "Set it as an environment variable, in a .env file, or pass --api-key.",
            file=sys.stderr,
        )
        sys.exit(1)
    return key


def _resolve_output_dir(pdf_path: Path, output_dir: Path | None) -> Path:
    dest = output_dir if output_dir is not None else pdf_path.parent
    dest.mkdir(parents=True, exist_ok=True)
    return dest


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
    )

    pdf_path: Path = args.pdf_path.resolve()
    if not pdf_path.exists():
        print(f"Error: file not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)
    if not pdf_path.is_file():
        print(f"Error: not a file: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    size = pdf_path.stat().st_size
    if size > SIZE_LIMIT_BYTES:
        print(
            f"Error: {pdf_path.name} is {size / 1024 / 1024:.1f} MB, which exceeds the 50 MB limit.",
            file=sys.stderr,
        )
        sys.exit(1)

    api_key = _get_api_key(args.api_key)
    stem = pdf_path.stem

    client = build_client(api_key)

    try:
        file_id, signed_url = upload_pdf(client, pdf_path)
        try:
            response = run_ocr(client, signed_url)
        finally:
            try:
                client.files.delete(file_id=file_id)
                logger.debug("Deleted remote file %s", file_id)
            except Exception as exc:
                logger.warning("Could not delete remote file %s: %s", file_id, exc)
    except SDKError as exc:
        print(f"Error: Mistral API error {exc.status_code}: {exc}", file=sys.stderr)
        sys.exit(1)

    pages = extract_pages(response)

    output_dir = _resolve_output_dir(pdf_path, args.output_dir)

    id_to_path: dict[str, Path] = {}
    if not args.no_images:
        id_to_path = save_images(pages, output_dir, stem)
        logger.info("Saved %d image(s)", len(id_to_path))

    md_output_path = output_dir / f"{stem}.md"
    combined = combine_pages(pages)

    if id_to_path:
        combined = rewrite_image_refs(combined, id_to_path, md_output_path)

    write_markdown(combined, md_output_path)
    print(str(md_output_path))
