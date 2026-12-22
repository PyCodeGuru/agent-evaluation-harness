"""Load plain-text (.txt/.md) or structured (.json) agent traces."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Trace, VerificationStep

SUPPORTED_EXTENSIONS = {".json", ".txt", ".md"}


def _as_str_tuple(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        s = value.strip()
        return (s,) if s else ()
    if isinstance(value, list):
        return tuple(str(v).strip() for v in value if str(v).strip())
    return (str(value).strip(),)


def _parse_verifications(raw: Any) -> tuple[VerificationStep, ...]:
    if not isinstance(raw, list):
        return ()
    steps: list[VerificationStep] = []
    for item in raw:
        if isinstance(item, dict):
            cmd = str(item.get("command") or "").strip()
            exit_code = item.get("exit_code")
            if isinstance(exit_code, bool) or not isinstance(exit_code, int):
                exit_code = None
            output = str(item.get("output") or "").strip()
            steps.append(VerificationStep(command=cmd, exit_code=exit_code, output=output))
    return tuple(steps)


def load_trace(path: str | Path) -> Trace:
    """Load a single trace file from disk."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Trace file not found: {p}")

    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        payload = json.loads(text)
        if not isinstance(payload, dict):
            raise ValueError(f"{p}: JSON trace must be an object")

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
        claims_success = claims_raw if isinstance(claims_raw, bool) else None

        return Trace(
            trace_id=str(payload.get("trace_id") or p.stem),
            source=str(p),
            format="json",
            raw_text="\n".join(raw_parts).strip(),
            goal=str(payload.get("goal") or "").strip(),
            evidence=_as_str_tuple(payload.get("evidence")),
            verification=_parse_verifications(payload.get("verification")),
            uncertainties=_as_str_tuple(payload.get("uncertainties")),
            next_step=str(payload.get("next_step") or "").strip(),
            owner=str(payload.get("owner") or "").strip(),
            claims_success=claims_success,
            metadata=payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {},
        )

    return Trace(
        trace_id=p.stem,
        source=str(p),
        format="text",
        raw_text=text,
    )


def discover_traces(target: str | Path) -> list[Path]:
    """Return sorted trace files under a directory (or the single file itself)."""
    p = Path(target)
    if p.is_file():
        return [p]
    if not p.is_dir():
        raise FileNotFoundError(f"Path not found: {p}")
    return sorted(
        f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )
