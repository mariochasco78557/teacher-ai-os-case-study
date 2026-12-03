#!/usr/bin/env python3
"""Docs-as-code demo: Markdown with a YAML header -> PDF (headless Chromium) and DOCX.

Usage:
  python build.py                 # validate and build everything into ./out
  python build.py --check         # validate headers only, write nothing
  python build.py --only pdf      # build just one format (pdf or docx)
  python build.py --out build_dir # choose the output folder

Header fields (all in the YAML block at the top of each content file):
  title:        str, shown in the page header
  code:         str, short identifier such as "GH-S01"
  audience:     "students" or "teacher"
  output:       str, file name without extension (letters, digits, _ and -)
  orientation:  optional, "portrait" (default) or "landscape"
"""
import argparse
import hashlib
import html
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from string import Template

import markdown
import yaml

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
TEMPLATES = ROOT / "templates"

# Neutral values so no user name or local path leaks into the output metadata.
NEUTRAL_AUTHOR = "Docs-as-code demo"
FIXED_DATE = (2000, 1, 1, 0, 0, 0)  # used for DOCX core properties and zip entries

# Minimal schema: field -> (type, required, allowed values or None)
SCHEMA = {
    "title": (str, True, None),
    "code": (str, True, None),
    "audience": (str, True, {"students", "teacher"}),
    "output": (str, True, None),
    "orientation": (str, False, {"portrait", "landscape"}),
}
AUDIENCE_LABEL = {"students": "Student material", "teacher": "Teacher notes"}


class ValidationError(Exception):
    pass


def read_source(path: Path) -> tuple[dict, str]:
    """Split a content file into (validated header, Markdown body)."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValidationError(f"{path.name}: missing YAML header between '---' lines")
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        raise ValidationError(f"{path.name}: header is not valid YAML ({exc})") from exc
    if not isinstance(meta, dict):
        raise ValidationError(f"{path.name}: header must be a mapping of fields")
    validate(meta, path.name)
    return meta, m.group(2)


def validate(meta: dict, name: str) -> None:
    """Check required fields, types and allowed values; fail with a clear message."""
    for key, (typ, required, allowed) in SCHEMA.items():
        if key not in meta:
            if required:
                raise ValidationError(f"{name}: required field '{key}' is missing")
            continue
        value = meta[key]
        if not isinstance(value, typ):
            raise ValidationError(
                f"{name}: field '{key}' must be {typ.__name__}, got {type(value).__name__}")
        if allowed and value not in allowed:
            raise ValidationError(
                f"{name}: field '{key}' must be one of {sorted(allowed)}, got '{value}'")
    unknown = set(meta) - set(SCHEMA)
    if unknown:
        raise ValidationError(f"{name}: unknown field(s) {sorted(unknown)}")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", meta["output"]):
        raise ValidationError(f"{name}: 'output' may only contain letters, digits, _ and -")


def to_html(meta: dict, body_md: str) -> str:
    """Render Markdown into the neutral HTML template."""
    body = markdown.markdown(body_md, extensions=["tables", "fenced_code", "sane_lists"])
    page = Template((TEMPLATES / "base.html").read_text(encoding="utf-8"))
    return page.substitute(
        title=html.escape(meta["title"]),
        code=html.escape(meta["code"]),
        audience_label=AUDIENCE_LABEL[meta["audience"]],
        css=(TEMPLATES / "style.css").read_text(encoding="utf-8"),
        body=body,
    )


def header_template(meta: dict) -> str:
    """Running header and page-number footer used by Chromium's PDF printer."""
    return (f'<div style="width:100%;font-family:Arial;font-size:8pt;color:#5b6770;'
            f'padding:0 16mm;">{html.escape(meta["title"])}</div>')


FOOTER = ('<div style="width:100%;font-family:Arial;font-size:8pt;color:#5b6770;'
          'padding:0 16mm;text-align:right;">Page <span class="pageNumber"></span>'
          ' of <span class="totalPages"></span></div>')


def write_pdf(page, meta: dict, html_doc: str, dest: Path) -> None:
    landscape = meta.get("orientation") == "landscape"
    page.set_content(html_doc, wait_until="load")
    page.pdf(path=str(dest), format="A4", landscape=landscape, print_background=True,
             display_header_footer=True, header_template=header_template(meta),
             footer_template=FOOTER,
             margin={"top": "22mm", "bottom": "18mm", "left": "16mm", "right": "16mm"})


def write_docx(meta: dict, html_doc: str, dest: Path) -> None:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from htmldocx import HtmlToDocx

    doc = Document()
    section = doc.sections[0]
    if meta.get("orientation") == "landscape":
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = section.page_height, section.page_width
    section.header.paragraphs[0].text = f'{meta["title"]}  |  {meta["code"]}'
    body = re.search(r"<body>(.*)</body>", html_doc, re.S).group(1)
    # htmldocx cannot handle empty table cells, so give them a non-breaking space.
    body = re.sub(r"<td>\s*</td>", "<td>&nbsp;</td>", body)
    HtmlToDocx().add_html_to_document(body, doc)
    props = doc.core_properties
    props.author = props.last_modified_by = NEUTRAL_AUTHOR
    props.title = meta["title"]
    props.created = props.modified = __import__("datetime").datetime(*FIXED_DATE)
    buf = io.BytesIO()
    doc.save(buf)
    # Rewrite the zip with fixed timestamps so identical input gives identical bytes.
    with zipfile.ZipFile(buf) as src, zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as out:
        for item in sorted(src.namelist()):
            info = zipfile.ZipInfo(item, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, src.read(item))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "out"), help="output folder (default: ./out)")
    ap.add_argument("--only", choices=["pdf", "docx"], help="build a single format")
    ap.add_argument("--check", action="store_true", help="validate headers and exit")
    ap.add_argument("--content", default=str(CONTENT), help="folder with .md files")
    args = ap.parse_args(argv)

    files = sorted(Path(args.content).glob("*.md"))
    if not files:
        print(f"No Markdown files found in {args.content}", file=sys.stderr)
        return 1
    try:
        sources = [(f, *read_source(f)) for f in files]
    except ValidationError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    if args.check:
        print(f"[OK] {len(sources)} file(s) valid")
        return 0

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    formats = [args.only] if args.only else ["pdf", "docx"]
    manifest = {}
    pdf_page = renderer = pw = None
    if "pdf" in formats:
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        renderer = pw.chromium.launch(headless=True)
        pdf_page = renderer.new_page()
    try:
        for path, meta, body_md in sources:
            doc_html = to_html(meta, body_md)
            for fmt in formats:
                dest = out / f'{meta["output"]}.{fmt}'
                if fmt == "pdf":
                    write_pdf(pdf_page, meta, doc_html, dest)
                else:
                    write_docx(meta, doc_html, dest)
                manifest[dest.name] = sha256(dest)
                print(f"[OK] {path.name} -> {dest.name}")
    finally:
        if renderer:
            renderer.close()
            pw.stop()
    entries = [{"file": k, "sha256": v} for k, v in sorted(manifest.items())]
    (out / "manifest.json").write_text(json.dumps({"files": entries}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
