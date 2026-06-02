"""JSON candidate extraction from LLM-style text."""

from __future__ import annotations

import re
from typing import Optional, Sequence

_FENCE_PATTERNS: Sequence[re.Pattern[str]] = (
    re.compile(r"```(?:json|jsonc|javascript|js)?\s*(.*?)```", re.IGNORECASE | re.DOTALL),
    re.compile(r"~~~(?:json|jsonc|javascript|js)?\s*(.*?)~~~", re.IGNORECASE | re.DOTALL),
    re.compile(r"'''(?:json|jsonc|javascript|js)?\s*(.*?)'''", re.IGNORECASE | re.DOTALL),
)


def _extract_balanced_at(source: str, start_idx: int) -> Optional[str]:
    """Return a balanced object/array substring starting at ``start_idx`` if possible."""

    if start_idx < 0 or start_idx >= len(source):
        return None

    open_char = source[start_idx]
    if open_char not in "[{":
        return None

    stack: list[str] = []
    pairs = {"{": "}", "[": "]"}
    in_string = False
    escape_next = False

    for index in range(start_idx, len(source)):
        char = source[index]

        if escape_next:
            escape_next = False
            continue
        if char == "\\":
            escape_next = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue

        if char in pairs:
            stack.append(pairs[char])
        elif char in "}]":
            if not stack or stack[-1] != char:
                return None
            stack.pop()
            if not stack:
                return source[start_idx : index + 1].strip()

    return None


def _candidate_start_indexes(text: str) -> list[int]:
    starts: list[int] = []
    for char in ("{", "["):
        index = -1
        while True:
            index = text.find(char, index + 1)
            if index == -1:
                break
            starts.append(index)
    return sorted(starts)


def extract_json_candidate(raw_text: str) -> Optional[str]:
    """Extract the most likely JSON object or array from raw model output.

    Supports Markdown backtick fences, tilde fences, quote fences, direct JSON,
    and prose-wrapped balanced object/list payloads. The returned string may
    still be malformed; pass it to ``parse_jsonish`` or ``repair_jsonish`` for
    parsing/repair.
    """

    if not raw_text:
        return None

    stripped = raw_text.strip()
    if not stripped:
        return None

    if (stripped.startswith("{") and stripped.endswith("}")) or (
        stripped.startswith("[") and stripped.endswith("]")
    ):
        return stripped

    for pattern in _FENCE_PATTERNS:
        match = pattern.search(raw_text)
        if not match:
            continue
        inner = (match.group(1) or "").strip()
        if not inner:
            continue
        for start_idx in _candidate_start_indexes(inner):
            candidate = _extract_balanced_at(inner, start_idx)
            if candidate:
                return candidate
        return inner

    for start_idx in _candidate_start_indexes(raw_text):
        candidate = _extract_balanced_at(raw_text, start_idx)
        if candidate:
            return candidate

    return None
