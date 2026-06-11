import json
import subprocess
import sys
from pathlib import Path

from json_rescue import __version__

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"


def run_cli(*args, input_text=None):
    return subprocess.run(
        [sys.executable, "-m", "json_rescue.cli", *args],
        cwd=ROOT,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_reads_file_and_pretty_prints():
    proc = run_cli(str(FIXTURES / "markdown_fenced.txt"), "--pretty")
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {"title": "Example", "items": [1, 2, 3]}
    assert "\n  " in proc.stdout


def test_cli_reads_stdin():
    proc = run_cli("--expect", "object", input_text='```json\n{"ok": true}\n```')
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {"ok": True}


def test_cli_strict_failure_has_nonzero_exit():
    raw = (FIXTURES / "trailing_commas.txt").read_text(encoding="utf-8")
    proc = run_cli("--strict", input_text=raw)
    assert proc.returncode == 1
    assert "json-rescue:" in proc.stderr


def test_cli_writes_output_file():
    scratch = ROOT / "output" / "_scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    out = scratch / "json_rescue_cli_test_parsed.json"
    try:
        proc = run_cli(str(FIXTURES / "prose_wrapped.txt"), "--out", str(out))
        assert proc.returncode == 0, proc.stderr
        assert json.loads(out.read_text(encoding="utf-8")) == {"ok": True, "count": 2}
    finally:
        out.unlink(missing_ok=True)


def test_cli_version_matches_package_version():
    proc = run_cli("--version")
    assert proc.returncode == 0
    assert proc.stdout.strip() == f"json-rescue {__version__}"
