"""Load plain-text (.txt/.md) or structured (.json) agent traces."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Trace, VerificationStep

SUPPORTED_EXTENSIONS = {".json", ".txt", ".md"}


class TraceLoadError(ValueError):
    """Raised when a trace file cannot be read, parsed, or validated."""


def _as_str_tuple(value: Any, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        s = value.strip()
        return (s,) if s else ()
    if isinstance(value, list):
        return tuple(str(v).strip() for v in value if str(v).strip())
    raise TraceLoadError(f"Field '{field}' must be a string or list of strings")


def _parse_verifications(raw: Any) -> tuple[VerificationStep, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TraceLoadError("Field 'verification' must be a list of step objects")
    steps: list[VerificationStep] = []
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            raise TraceLoadError(f"verification[{idx}] must be an object")
        cmd = str(item.get("command") or "").strip()
        exit_code = item.get("exit_code")
        if exit_code is not None and (isinstance(exit_code, bool) or not isinstance(exit_code, int)):
            raise TraceLoadError(f"verification[{idx}].exit_code must be an integer or null")
        output = str(item.get("output") or "").strip()
        steps.append(VerificationStep(command=cmd, exit_code=exit_code, output=output))
    return tuple(steps)


def load_trace(path: str | Path) -> Trace:
    """Load a single trace file from disk."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Trace file not found: {p}")
    if not p.is_file():
        raise TraceLoadError(f"Expected a trace file, got directory: {p}")

    ext = p.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise TraceLoadError(
            f"Unsupported file extension '{ext or '(none)'}' for {p} "
            f"(supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))})"
        )

    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise TraceLoadError(f"File is not valid UTF-8 text: {p}") from exc

    if ext == ".json":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise TraceLoadError(f"Malformed JSON in {p}: {exc.msg} (line {exc.lineno})") from exc

        if not isinstance(payload, dict):
            raise TraceLoadError(f"{p}: JSON trace must be an object")

        raw_parts: list[str] = []
        if isinstance(payload.get("raw_text"), str):
            raw_parts.append(payload["raw_text"])
        if isinstance(payload.get("summary"), str):
            raw_parts.append(payload["summary"])
        if isinstance(payload.get("events"), list):
            for ev in payload["events"]:
                if isinstance(ev, str):
                    raw_parts.append(ev)
                elif isinstance(ev, dict) and ev.get("message"):
                    raw_parts.append(str(ev["message"]))

        claims_raw = payload.get("claims_success")
        if claims_raw is not None and not isinstance(claims_raw, bool):
            raise TraceLoadError("Field 'claims_success' must be a boolean or null")

        return Trace(
            trace_id=str(payload.get("trace_id") or p.stem),
            source=str(p),
            format="json",
            raw_text="\n".join(raw_parts).strip(),
            goal=str(payload.get("goal") or "").strip(),
            evidence=_as_str_tuple(payload.get("evidence"), "evidence"),
            verification=_parse_verifications(payload.get("verification")),
            uncertainties=_as_str_tuple(payload.get("uncertainties"), "uncertainties"),
            next_step=str(payload.get("next_step") or "").strip(),
            owner=str(payload.get("owner") or "").strip(),
            claims_success=claims_raw,
            metadata=payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {},
        )

    return Trace(
        trace_id=p.stem,
        source=str(p),
        format="text",
        raw_text=text,
    )


def discover_traces(target: str | Path) -> list[Path]:
    """Return sorted supported trace files under a directory (or the single file itself)."""
    p = Path(target)
    if not p.exists():
        raise FileNotFoundError(f"Path not found: {p}")
    if p.is_file():
        return [p]
    return sorted(
        f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )
