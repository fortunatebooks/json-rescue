# Contributing to json-rescue

Thanks for helping make malformed LLM JSON less painful.

## Local setup

```bash
python -m pip install -e '.[dev]'
python -m pytest
python -m ruff check .
```

## Good contributions

- A small fixture that reproduces malformed model output.
- A regression test that describes the expected parse behavior.
- A conservative repair heuristic with clear guardrails.
- Documentation improvements and CLI examples.

## Repair policy

json-rescue should prefer predictable, auditable behavior over magical repair. Please keep
heuristics narrow and explain why a transformation is safe.

Strict mode must remain strict: it should extract JSON candidates, but it should not apply
syntax-changing repairs.

## Privacy

Do not add private prompts, customer data, API keys, provider logs, or proprietary model
outputs to tests or docs. Synthetic fixtures are preferred.
