from pathlib import Path

from json_rescue import parse_jsonish, pre_clean_json_string, repair_jsonish

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_valid_fenced_json():
    raw = (FIXTURES / "markdown_fenced.txt").read_text(encoding="utf-8")
    result = parse_jsonish(raw)
    assert result.ok
    assert result.value == {"title": "Example", "items": [1, 2, 3]}
    assert result.strategy == "extract+preclean"


def test_repairs_trailing_commas():
    raw = (FIXTURES / "trailing_commas.txt").read_text(encoding="utf-8")
    result = parse_jsonish(raw)
    assert result.ok
    assert result.value == {"name": "Ada", "skills": ["math", "logic"]}
    assert result.repair_used


def test_strict_mode_rejects_trailing_commas():
    raw = (FIXTURES / "trailing_commas.txt").read_text(encoding="utf-8")
    result = parse_jsonish(raw, strict=True)
    assert not result.ok
    assert result.error is not None
    assert result.error.stage == "json_decode"


def test_repairs_smart_quotes_used_as_json_syntax():
    raw = (FIXTURES / "malformed_quotes.txt").read_text(encoding="utf-8")
    result = parse_jsonish(raw)
    assert result.ok
    assert result.value == {"message": "Hello from smart quotes", "nested": {"ok": True}}


def test_recovers_partial_object_interior():
    result = parse_jsonish('"name": "Grace", "role": "compiler pioneer"')
    assert result.ok
    assert result.value == {"name": "Grace", "role": "compiler pioneer"}


def test_repair_jsonish_returns_compact_json():
    assert repair_jsonish('{name: "Ada",}') == '{"name":"Ada"}'


def test_pre_clean_does_not_modify_valid_json_text_values():
    raw = '{"quote": "“Hello”"}'
    assert pre_clean_json_string(raw) == raw


def test_type_expectation_failure_is_structured():
    result = parse_jsonish('[1, 2, 3]', expect=("object",))
    assert not result.ok
    assert result.error is not None
    assert result.error.stage == "type_check"


def test_expect_any_accepts_scalar_values():
    result = parse_jsonish('"plain string"', expect=("any",))
    assert result.ok
    assert result.value == "plain string"
