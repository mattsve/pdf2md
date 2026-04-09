# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install in editable mode with dev dependencies
uv sync --dev
# or
pip install -e ".[dev]"

# Run the tool
pdf2md path/to/file.pdf

# Lint
uv run ruff check src/

# Format
uv run ruff format src/

# Run tests
uv run pytest

# Run a single test file
uv run pytest tests/test_postprocess.py

# Run a single test
uv run pytest tests/test_postprocess.py::test_combine_pages
```

## Architecture

The tool is a thin CLI wrapper around the Mistral OCR API. The pipeline runs sequentially:

1. **`cli.py`** — entry point; parses args, validates the PDF, orchestrates the pipeline, and ensures the remote file is deleted after OCR (via `try/finally`)
2. **`ocr.py`** — uploads the PDF to Mistral, calls the OCR API, and parses the response into `PageResult` / `ImageData` dataclasses
3. **`images.py`** — decodes base64 image data from `PageResult` objects and writes them to disk; returns an `id → Path` mapping
4. **`postprocess.py`** — combines pages into a single Markdown string, rewrites inline image references to relative file paths using the `id → Path` map

The `MISTRAL_API_KEY` is loaded from the environment or a `.env` file via `python-dotenv`. The 50 MB size limit is enforced before upload; files exceeding it are rejected.
