# pdf2md

Convert PDF files to Markdown using [Mistral AI](https://mistral.ai) OCR. Embedded images are extracted and saved as separate files alongside the Markdown output.

## Prerequisites

- **Python 3.10 or newer** — [download here](https://www.python.org/downloads/)
- A **Mistral API key** — sign up at [console.mistral.ai](https://console.mistral.ai), then create an API key under *API Keys*

To check if Python is installed, open a terminal and run:

```
python --version
```

## Installation

### Using uv (recommended)

[uv](https://docs.astral.sh/uv/) is a fast Python package manager. Install it with:

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then install pdf2md as a standalone tool — no need to manage a Python environment yourself:

```
uv tool install git+https://github.com/mattsve/pdf2md.git
```

Or from local source:

```
uv tool install /path/to/pdf2md
```

### Using pip

```
pip install git+https://github.com/mattsve/pdf2md.git
```

Or from local source:

```
pip install /path/to/pdf2md
```

Either method installs the `pdf2md` command.

## Configuration

pdf2md needs your Mistral API key. You can provide it in one of three ways:

**Option A — Environment variable** (recommended)

```
export MISTRAL_API_KEY=your_key_here
```

**Option B — `.env` file**

Create a file named `.env` in the directory where you run the command:

```
MISTRAL_API_KEY=your_key_here
```

**Option C — Command-line flag**

```
pdf2md --api-key your_key_here document.pdf
```

## Usage

```
pdf2md PDF_PATH [options]
```

**Basic example** — converts `report.pdf` and writes `report.md` (plus any images) in the same folder:

```
pdf2md report.pdf
```

**Write output to a specific folder:**

```
pdf2md report.pdf --output-dir ./output
```

**Skip image extraction** (images stay as inline base64 in the Markdown):

```
pdf2md report.pdf --no-images
```

**Show detailed logs:**

```
pdf2md report.pdf --verbose
```

## Output

Given `report.pdf`, the tool produces:

```
report.md           ← Markdown text
report-img-0-0.jpeg ← images extracted from the PDF
report-img-0-1.jpeg
...
```

The Markdown file references images with relative paths, so they display correctly in any Markdown viewer or editor when kept in the same folder.

The path to the output Markdown file is printed to the terminal when complete.

## All options

| Flag | Description |
|------|-------------|
| `PDF_PATH` | Path to the input PDF file |
| `-o`, `--output-dir DIR` | Output directory (default: same folder as the PDF) |
| `--no-images` | Skip image extraction; keep images as inline base64 |
| `--api-key KEY` | Mistral API key (overrides environment variable) |
| `-v`, `--verbose` | Show debug-level log output |
