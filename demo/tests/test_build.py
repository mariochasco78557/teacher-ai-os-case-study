"""Tests for the docs-as-code demo. Run from the demo folder: pytest"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parent.parent
BUILD = DEMO / "build.py"
EXPECTED = {"GH-S01_sensors", "GH-S02_alarm", "GH-R01_rubric"}


def run(*args):
    return subprocess.run([sys.executable, str(BUILD), *args], capture_output=True, text=True)


def test_check_accepts_real_content():
    r = run("--check")
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("bad_header, message", [
    ("title: Only a title", "required field 'code'"),
    ('title: "x"\ncode: "A"\naudience: martians\noutput: "a"', "audience"),
    ('title: 5\ncode: "A"\naudience: students\noutput: "a"', "must be str"),
])
def test_check_rejects_bad_header(tmp_path, bad_header, message):
    (tmp_path / "bad.md").write_text(f"---\n{bad_header}\n---\nBody\n")
    r = run("--check", "--content", str(tmp_path))
    assert r.returncode == 1
    assert message in r.stderr


def test_check_rejects_missing_header(tmp_path):
    (tmp_path / "bad.md").write_text("No header here\n")
    assert run("--check", "--content", str(tmp_path)).returncode == 1


@pytest.fixture(scope="module")
def two_builds(tmp_path_factory):
    outs = []
    for name in ("a", "b"):
        out = tmp_path_factory.mktemp(name)
        r = run("--out", str(out))
        assert r.returncode == 0, r.stderr
        outs.append(out)
    return outs


def test_build_produces_expected_files(two_builds):
    out = two_builds[0]
    for stem in EXPECTED:
        for ext in ("pdf", "docx"):
            f = out / f"{stem}.{ext}"
            assert f.exists() and f.stat().st_size > 0, f
    assert (out / "manifest.json").exists()
    assert (out / "GH-S01_sensors.pdf").read_bytes().startswith(b"%PDF")


def test_manifest_is_stable(two_builds):
    a, b = [json.loads((o / "manifest.json").read_text())["files"] for o in two_builds]
    assert [e["file"] for e in a] == [e["file"] for e in b]
    # Chromium embeds a creation timestamp, so PDF bytes are not reproducible:
    # for PDFs we only compare existence and size > 0 (done above). DOCX output
    # is made deterministic (fixed zip dates and core properties), so its hashes
    # must match exactly.
    for ea, eb in zip(a, b):
        if ea["file"].endswith(".docx"):
            assert ea["sha256"] == eb["sha256"], ea["file"]


def test_only_flag_builds_single_format(tmp_path):
    r = run("--only", "docx", "--out", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert not list(tmp_path.glob("*.pdf"))
    assert len(list(tmp_path.glob("*.docx"))) == len(EXPECTED)
