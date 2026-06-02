"""Safe pre-cleaning helpers for JSON-ish strings."""

from __future__ import annotations

import json
import re

_SMART_QUOTES = {
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2033": '"',
    "\u2036": '"',
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
}

_SAFE_UNICODE_REPLACEMENTS = {
    "\u00a0": " ",
    "\u2011": "-",
    "\u2013": "-",
    "\u2014": "-",
}


def normalize_smart_quotes(text: str) -> str:
    """Normalize typographic quotes in a JSON-ish string.

    This is intended for cases where smart quotes are being used as JSON syntax,
    not as meaningful text inside already-valid JSON. ``pre_clean_json_string``
    only calls this after confirming the input is not valid as-is.
    """

    for source, replacement in _SMART_QUOTES.items():
        text = text.replace(source, replacement)
    return text


def _fix_unescaped_quotes_and_controls(jsonish: str) -> str:
    result: list[str] = []
    in_string = False
    escape_next = False
    index = 0
    controls = {"\n": "\\n", "\r": "\\r", "\t": "\\t"}

    while index < len(jsonish):
        char = jsonish[index]

        if escape_next:
            result.append(char)
            escape_next = False
            index += 1
            continue

        if char == "\\":
            result.append(char)
            escape_next = True
            index += 1
            continue

        if char == '"':
            if not in_string:
                in_string = True
                result.append(char)
                index += 1
                continue

            next_non_space = index + 1
            while next_non_space < len(jsonish) and jsonish[next_non_space] in " \t\n\r":
                next_non_space += 1
            next_char = jsonish[next_non_space] if next_non_space < len(jsonish) else None

            if next_char in (":", ",", "}", "]", None):
                in_string = False
                result.append(char)
            else:
                result.append('\\"')
            index += 1
            continue

        if in_string and char in controls:
            result.append(controls[char])
            index += 1
            continue

        result.append(char)
        index += 1

    return "".join(result)


def _quote_bare_keys(jsonish: str) -> str:
    return re.sub(r'([\{,])\s*([A-Za-z_][A-Za-z0-9_\-]*)\s*:', r'\1 "\2":', jsonish)


def _remove_trailing_commas(jsonish: str) -> str:
    return re.sub(r",\s*([}\]])", r"\1", jsonish)


def pre_clean_json_string(jsonish: str, *, strict: bool = False) -> str:
    """Clean high-confidence JSON-ish syntax problems.

    In non-strict mode this fixes common LLM output issues: code-fence leftovers,
    trailing commas, smart quotes used as syntax, bare object keys, raw control
    characters inside strings, and a few Unicode whitespace/dash variants.

    In strict mode, only whitespace and fence residue are removed; ambiguous
    mutation is left to the caller.
    """

    if not jsonish:
        return jsonish

    cleaned = jsonish.strip().strip("\ufeff")
    if not cleaned:
        return cleaned

    try:
        json.loads(cleaned)
        return cleaned
    except json.JSONDecodeError:
        pass

    if strict:
        return cleaned

    for source, replacement in _SAFE_UNICODE_REPLACEMENTS.items():
        cleaned = cleaned.replace(source, replacement)

    cleaned = normalize_smart_quotes(cleaned)
    cleaned = _quote_bare_keys(cleaned)
    cleaned = _fix_unescaped_quotes_and_controls(cleaned)
    cleaned = _remove_trailing_commas(cleaned)
    return cleaned
