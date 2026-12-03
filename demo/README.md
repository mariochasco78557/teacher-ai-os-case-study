# Docs-as-code demo

A small, runnable version of the generator pattern used to produce teaching materials: write Markdown with a YAML header, get a PDF and a DOCX.

All content in `content/` is fictional example content.

## What it demonstrates

- Header validation against a minimal schema (required fields, types, allowed values) with clear errors, plus a `--check` mode that validates without generating anything.
- Markdown to HTML with a neutral template (`templates/`), then HTML to PDF with headless Chromium through Playwright.
- The same HTML to DOCX with python-docx and htmldocx.
- Deterministic file names and a `manifest.json` with the sha256 of every output. DOCX files are byte-reproducible; PDFs are not, because Chromium embeds a timestamp.
- Neutral PDF and DOCX metadata (no user name or local paths).

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python build.py            # writes ./out (git-ignored)
python build.py --check    # validate only
python build.py --only pdf --out some_dir
pytest
```

## How it relates to the real system

In production the same pattern generates every material of a full multi-session unit from Markdown sources. A second script then delivers the results to Google Docs and Drive. That delivery step runs in dry-run mode by default, makes a backup copy first and verifies each upload with an MD5 check. This demo covers only the build half.
