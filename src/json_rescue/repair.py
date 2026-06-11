"""JSON-ish parsing and deterministic repair pipeline."""

from __future__ import annotations

import json
from typing import Any, Callable, Optional, Sequence

from .clean import pre_clean_json_string
from .extract import extract_json_candidate
from .result import JsonRescueError, JsonRescueResult

RepairFunction = Callable[[str], str]


def _matches_expect(value: Any, expect: Sequence[str]) -> bool:
    if not expect:
        return True
    normalized = {item.lower() for item in expect}
    if "any" in normalized:
        return True
    if isinstance(value, dict):
        return "object" in normalized or "dict" in normalized
    if isinstance(value, list):
        return "array" in normalized or "list" in normalized
    if isinstance(value, str):
        return "string" in normalized or "str" in normalized
    if isinstance(value, bool):
        return "boolean" in normalized or "bool" in normalized
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return "number" in normalized or "int" in normalized or "float" in normalized
    if value is None:
        return "null" in normalized or "none" in normalized
    return False


def _decode(candidate: str) -> tuple[bool, Any, Optional[JsonRescueError]]:
    try:
        return True, json.loads(candidate), None
    except json.JSONDecodeError as exc:
        return False, None, JsonRescueError(
            message=str(exc),
            stage="json_decode",
            exception_type=type(exc).__name__,
            context={"line": exc.lineno, "column": exc.colno, "position": exc.pos},
        )


def _salvage_partial_payload(cleaned: str, *, strict: bool) -> Optional[tuple[Any, str, str]]:
    """Try conservative outer-bound and wrapper recovery."""

    candidates: list[tuple[str, str]] = []
    first_brace, last_brace = cleaned.find("{"), cleaned.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        candidates.append(("salvage:object_bounds", cleaned[first_brace : last_brace + 1]))

    first_bracket, last_bracket = cleaned.find("["), cleaned.rfind("]")
    if first_bracket != -1 and last_bracket > first_bracket:
        candidates.append(("salvage:array_bounds", cleaned[first_bracket : last_bracket + 1]))

    if cleaned.startswith('"') and ":" in cleaned[:120]:
        wrapped = cleaned if cleaned.endswith("}") else f"{{{cleaned}}}"
        candidates.append(("salvage:object_wrapper", wrapped))

    for strategy, candidate in candidates:
        recleaned = pre_clean_json_string(candidate, strict=strict)
        ok, value, _ = _decode(recleaned)
        if ok:
            return value, strategy, recleaned

    return None


def repair_jsonish(raw_text: str, *, strict: bool = False) -> str:
    """Return a cleaned JSON string when deterministic repair can produce one.

    Raises ``ValueError`` if the input cannot be repaired into valid JSON.
    """

    result = parse_jsonish(raw_text, strict=strict)
    if not result.ok:
        raise ValueError(str(result.error))
    return json.dumps(result.value, ensure_ascii=False, separators=(",", ":"))


def parse_jsonish(
    raw_text: str,
    *,
    strict: bool = False,
    expect: Sequence[str] = ("object", "array"),
    repair_fn: Optional[RepairFunction] = None,
) -> JsonRescueResult:
    """Extract and parse JSON-ish LLM output without external API calls by default.

    Args:
        raw_text: Model response, file content, or direct JSON-ish text.
        strict: If true, avoid syntax mutations beyond extraction and whitespace
            cleanup. This rejects trailing commas, smart quote syntax, and bare
            keys instead of silently fixing them.
        expect: Accepted top-level JSON types. Defaults to objects and arrays.
        repair_fn: Optional user-supplied final repair hook. json-rescue never
            calls an external service unless the caller provides this function.
    """

    if raw_text is None:
        raw_text = ""

    extracted = extract_json_candidate(raw_text) or raw_text.strip()
    if not extracted:
        return JsonRescueResult(
            ok=False,
            error=JsonRescueError("No JSON candidate found", stage="extract"),
            strategy="extract:none",
            extracted="",
            cleaned="",
        )

    # Strict mode first tries the exact extracted candidate. Non-strict mode uses
    # the pre-cleaned candidate immediately.
    candidates: list[tuple[str, str, bool]] = []
    if strict:
        candidates.append(("extract", extracted.strip(), False))
    cleaned = pre_clean_json_string(extracted, strict=strict)
    candidates.append(("extract+preclean", cleaned, cleaned != extracted.strip()))

    last_error: Optional[JsonRescueError] = None
    for strategy, candidate, repaired in candidates:
        ok, value, error = _decode(candidate)
        if ok:
            if _matches_expect(value, expect):
                return JsonRescueResult(
                    ok=True,
                    value=value,
                    strategy=strategy,
                    extracted=extracted,
                    cleaned=candidate,
                    repair_used=repaired,
                )
            last_error = JsonRescueError(
                message=f"Unexpected top-level JSON type: {type(value).__name__}",
                stage="type_check",
                context={"expect": list(expect)},
            )
        else:
            last_error = error

    if not strict:
        salvaged = _salvage_partial_payload(cleaned, strict=strict)
        if salvaged is not None:
            value, strategy, salvaged_cleaned = salvaged
            if _matches_expect(value, expect):
                return JsonRescueResult(
                    ok=True,
                    value=value,
                    strategy=strategy,
                    extracted=extracted,
                    cleaned=salvaged_cleaned,
                    repair_used=True,
                )

    if repair_fn is not None:
        try:
            repaired_raw = repair_fn(cleaned)
            repaired_extracted = extract_json_candidate(repaired_raw) or repaired_raw.strip()
            repaired_cleaned = pre_clean_json_string(repaired_extracted, strict=strict)
            ok, value, error = _decode(repaired_cleaned)
            if ok and _matches_expect(value, expect):
                return JsonRescueResult(
                    ok=True,
                    value=value,
                    strategy="repair_fn",
                    extracted=repaired_extracted,
                    cleaned=repaired_cleaned,
                    repair_used=True,
                )
            last_error = error or JsonRescueError(
                message=f"Unexpected top-level JSON type: {type(value).__name__}",
                stage="type_check",
                context={"expect": list(expect)},
            )
        except Exception as exc:  # noqa: BLE001 - user repair hooks may raise arbitrary exceptions.
            last_error = JsonRescueError(
                message=str(exc),
                stage="repair_fn",
                exception_type=type(exc).__name__,
            )

    return JsonRescueResult(
        ok=False,
        error=last_error or JsonRescueError("Unable to parse JSON", stage="parse"),
        strategy="failed",
        extracted=extracted,
        cleaned=cleaned,
    )
