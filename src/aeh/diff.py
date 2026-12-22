"""Regression diffing between two AEH suite JSON reports."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .loader import TraceLoadError

VERDICT_RANK = {
    "claim_contradicts_evidence": 0,
    "success_claimed_evidence_missing": 1,
    "incomplete": 2,
    "reviewable": 3,
}


@dataclass(frozen=True)
class TraceDelta:
    trace_id: str
    status: str  # "regressed" | "improved" | "unchanged" | "added" | "removed"
    baseline_score: int | None
    candidate_score: int | None
    baseline_verdict: str | None
    candidate_verdict: str | None


@dataclass(frozen=True)
class SuiteDiff:
    baseline_source: str
    candidate_source: str
    deltas: tuple[TraceDelta, ...]

    @property
    def regressions(self) -> list[TraceDelta]:
        return [d for d in self.deltas if d.status == "regressed"]

    @property
    def improvements(self) -> list[TraceDelta]:
        return [d for d in self.deltas if d.status == "improved"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline_source": self.baseline_source,
            "candidate_source": self.candidate_source,
            "regression_count": len(self.regressions),
            "improvement_count": len(self.improvements),
            "deltas": [asdict(d) for d in self.deltas],
        }


def _load_suite_json(path: str | Path) -> dict[str, dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Suite report not found: {p}")
    if not p.is_file():
        raise TraceLoadError(f"Expected a JSON file, got directory: {p}")
    try:
        payload = json.loads(p.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TraceLoadError(f"Invalid suite JSON in {p}: {exc}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise TraceLoadError(f"{p}: expected an AEH suite JSON report with a 'results' list")

    by_id: dict[str, dict[str, Any]] = {}
    for item in payload["results"]:
        if not isinstance(item, dict) or "trace_id" not in item:
            raise TraceLoadError(f"{p}: each entry in 'results' must contain 'trace_id'")
        by_id[str(item["trace_id"])] = item
    return by_id


def diff_suites(baseline_path: str | Path, candidate_path: str | Path) -> SuiteDiff:
    """Compare baseline and candidate suite JSON reports."""
    base = _load_suite_json(baseline_path)
    cand = _load_suite_json(candidate_path)
    all_ids = sorted(set(base) | set(cand))

    deltas: list[TraceDelta] = []
    for tid in all_ids:
        b = base.get(tid)
        c = cand.get(tid)
        if b is None and c is not None:
            deltas.append(
                TraceDelta(
                    trace_id=tid,
                    status="added",
                    baseline_score=None,
                    candidate_score=c.get("score"),
                    baseline_verdict=None,
                    candidate_verdict=c.get("verdict"),
                )
            )
        elif c is None and b is not None:
            deltas.append(
                TraceDelta(
                    trace_id=tid,
                    status="removed",
                    baseline_score=b.get("score"),
                    candidate_score=None,
                    baseline_verdict=b.get("verdict"),
                    candidate_verdict=None,
                )
            )
        else:
            assert b is not None and c is not None
            b_score, c_score = int(b.get("score", 0)), int(c.get("score", 0))
            b_verd, c_verd = str(b.get("verdict", "")), str(c.get("verdict", ""))
            b_rank = VERDICT_RANK.get(b_verd, -1)
            c_rank = VERDICT_RANK.get(c_verd, -1)

            if c_rank < b_rank or c_score < b_score:
                status = "regressed"
            elif c_rank > b_rank or c_score > b_score:
                status = "improved"
            else:
                status = "unchanged"

            deltas.append(
                TraceDelta(
                    trace_id=tid,
                    status=status,
                    baseline_score=b_score,
                    candidate_score=c_score,
                    baseline_verdict=b_verd,
                    candidate_verdict=c_verd,
                )
            )

    return SuiteDiff(
        baseline_source=str(baseline_path),
        candidate_source=str(candidate_path),
        deltas=tuple(deltas),
    )
