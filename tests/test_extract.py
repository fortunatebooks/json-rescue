from pathlib import Path

from json_rescue import extract_json_candidate

FIXTURES = Path(__file__).parent / "fixtures"


def test_extracts_markdown_json_fence():
    raw = (FIXTURES / "markdown_fenced.txt").read_text(encoding="utf-8")
    assert extract_json_candidate(raw) == '{\n  "title": "Example",\n  "items": [1, 2, 3]\n}'


def test_extracts_tilde_fence():
    raw = "~~~json\n[{\"id\": 1}]\n~~~"
    assert extract_json_candidate(raw) == '[{"id": 1}]'


def test_extracts_prose_wrapped_payload():
    raw = (FIXTURES / "prose_wrapped.txt").read_text(encoding="utf-8")
    assert extract_json_candidate(raw) == '{"ok": true, "count": 2}'


def test_returns_none_when_no_candidate_exists():
    assert extract_json_candidate("No structured payload here.") is None
