# json-rescue

[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**json-rescue** is a tiny Python library and CLI for extracting and repairing JSON-ish
payloads from LLM responses, Markdown code fences, prose wrappers, and common syntax
mistakes.

It is deterministic by default. It makes **no API calls**, does not log your prompts, and
does not depend on any provider SDK.

```bash
json-rescue response.txt --pretty
cat response.txt | json-rescue --strict --out parsed.json
```

```python
from json_rescue import parse_jsonish

result = parse_jsonish(raw_llm_response)
if result.ok:
    print(result.value)
else:
    print(result.error)
```

## Why this exists

Even with structured-output settings, real systems still encounter responses like:

- Markdown-fenced JSON: ```` ```json { ... } ``` ````
- prose-wrapped payloads: `Here is the JSON: {...}`
- trailing commas in objects or arrays
- smart quotes used as JSON syntax
- bare object keys: `{name: "Ada"}`
- partial object interiors: `"name": "Ada", "role": "engineer"`

json-rescue provides a small, auditable fallback layer for agents, evals, data pipelines,
CI jobs, and structured-output workflows.

## Features

- Extracts JSON from:
  - `````json` Markdown fences
  - plain backtick fences
  - `~~~` tilde fences
  - triple-quote fences
  - prose-wrapped balanced object/list payloads
- Repairs common LLM JSON mistakes:
  - trailing commas
  - smart quotes used as syntax
  - bare object keys
  - raw newlines/tabs inside strings
  - partial dict/list payloads where recovery is unambiguous
- Returns structured errors instead of crashing.
- Offers strict mode for callers that do not want ambiguous mutation.
- Provides a CLI and a Python API.
- Uses only the Python standard library at runtime.
- Avoids external API calls by default. Optional repair hooks are caller-supplied.

## Installation

From PyPI, once published:

```bash
pip install json-rescue
```

From a fresh checkout or fork:

```bash
cd json-rescue
python -m pip install -e .
```

For development:

```bash
python -m pip install -e '.[dev]'
python -m pytest
```

## CLI usage

### Parse a file

```bash
json-rescue response.txt
```

### Parse stdin and pretty-print

```bash
cat response.txt | json-rescue --pretty
```

### Strict mode

Strict mode extracts candidates but rejects repairs such as trailing-comma removal,
smart-quote normalization, and bare-key quoting.

```bash
json-rescue response.txt --strict --out parsed.json
```

### Validate the expected top-level type

```bash
json-rescue response.txt --expect object
json-rescue response.txt --expect array
```

Supported expectations are `object`, `array`, `string`, `number`, `boolean`, `null`, and
`any`. The CLI defaults to `any`, so it accepts any valid top-level JSON value unless
you choose a narrower expectation.

### Include parser metadata

```bash
json-rescue response.txt --metadata --pretty
```

Example metadata:

```json
{
  "ok": true,
  "value": {"ok": true},
  "error": null,
  "strategy": "extract+preclean",
  "repair_used": false
}
```

### Exit status

The CLI exits with `0` when parsing succeeds and `1` when extraction, repair, JSON
decoding, or top-level type validation fails.

## Python API

### Parse JSON-ish text

```python
from json_rescue import parse_jsonish

raw = '''Here is the result:
```json
{"name": "Ada", "skills": ["math", "logic",],}
```
'''

result = parse_jsonish(raw)
assert result.ok
assert result.value == {"name": "Ada", "skills": ["math", "logic"]}
```

### Extract without parsing

```python
from json_rescue import extract_json_candidate

candidate = extract_json_candidate("The result is {\"ok\": true}. Thanks!")
assert candidate == '{"ok": true}'
```

### Use strict mode

```python
from json_rescue import parse_jsonish

result = parse_jsonish('{"items": [1, 2,],}', strict=True)
assert not result.ok
print(result.error)
```

### Require a value or raise

```python
result = parse_jsonish(raw)
payload = result.require_value()
```

### Provide an optional repair hook

json-rescue never calls an external model or service by default. If you want a final
fallback, supply your own function:

```python
def my_repair_hook(cleaned_jsonish: str) -> str:
    # Call your own service, local model, or custom sanitizer here.
    return cleaned_jsonish

result = parse_jsonish(raw, repair_fn=my_repair_hook)
```

## API reference

### `parse_jsonish(raw_text, *, strict=False, expect=("object", "array"), repair_fn=None)`

Extracts, cleans, and parses a JSON-ish string. Returns `JsonRescueResult`.

By default, the Python API accepts top-level objects and arrays because those are the
most common LLM structured-output payloads. Pass `expect=("any",)` or `expect=()` to
accept scalar JSON values such as strings, numbers, booleans, and `null`.

### `extract_json_candidate(raw_text)`

Returns the most likely JSON substring or `None`.

### `pre_clean_json_string(jsonish, *, strict=False)`

Applies deterministic cleanup to an already-extracted JSON-ish string.

### `repair_jsonish(raw_text, *, strict=False)`

Returns compact valid JSON text or raises `ValueError`.

### `JsonRescueResult`

Important fields:

- `ok`: whether parsing succeeded
- `value`: parsed Python value when `ok` is true
- `error`: `JsonRescueError` when `ok` is false
- `strategy`: the successful strategy name
- `extracted`: extracted JSON-ish candidate
- `cleaned`: cleaned JSON-ish candidate
- `repair_used`: whether json-rescue changed syntax or used a repair hook

## What json-rescue will not do

- It will not silently call an AI provider.
- It will not store, log, or upload prompt/response text.
- It will not guarantee semantic correctness of model output.
- It is not a JSON5 parser. Repairs are intentionally small and targeted.

## Project status

`0.1.0` is an alpha release. The API is small, but edge-case behavior may evolve as
fixtures and bug reports grow.

## Development

```bash
python -m pip install -e '.[dev]'
python -m pytest
python -m ruff check .
python -m build
```

The test suite uses synthetic fixtures only; no private prompts, provider logs, or
application data are included.

## Security

Please report security issues privately. See [SECURITY.md](SECURITY.md).

## License

MIT. See [LICENSE](LICENSE).
