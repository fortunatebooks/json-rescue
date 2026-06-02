"""Structured return objects for json-rescue."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class JsonRescueError:
    """Machine-readable error details for an unsuccessful parse."""

    message: str
    stage: str
    exception_type: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        if self.exception_type:
            return f"{self.stage}: {self.exception_type}: {self.message}"
        return f"{self.stage}: {self.message}"


@dataclass(frozen=True)
class JsonRescueResult:
    """Result returned by :func:`json_rescue.parse_jsonish`.

    The parser never raises for normal malformed-input cases. Check ``ok`` before
    reading ``value``.
    """

    ok: bool
    value: Any = None
    error: Optional[JsonRescueError] = None
    strategy: str = ""
    extracted: str = ""
    cleaned: str = ""
    repair_used: bool = False

    def require_value(self) -> Any:
        """Return the parsed value or raise ``ValueError`` with the structured error."""

        if self.ok:
            return self.value
        raise ValueError(str(self.error) if self.error else "JSON rescue failed")

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serializable representation of the result."""

        return {
            "ok": self.ok,
            "value": self.value,
            "error": None if self.error is None else {
                "message": self.error.message,
                "stage": self.error.stage,
                "exception_type": self.error.exception_type,
                "context": self.error.context,
            },
            "strategy": self.strategy,
            "extracted": self.extracted,
            "cleaned": self.cleaned,
            "repair_used": self.repair_used,
        }

    def to_json(self, *, indent: Optional[int] = 2) -> str:
        """Serialize the result metadata as JSON."""

        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)
