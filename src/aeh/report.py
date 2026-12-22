"""Render EvaluationResult objects as Markdown or JSON."""

from __future__ import annotations

import json
from collections import Counter

from .models import EvaluationResult

VERDICT_BADGE = {
    "reviewable": "PASS (reviewable)",
    "incomplete": "WARN (incomplete)",
    "success_claimed_evidence_missing": "FAIL (success claimed, evidence missing)",
    "claim_contradicts_evidence": "FAIL (claim contradicts failing verification)",
}


def render_single_markdown(result: EvaluationResult) -> str:
    lines = [
        f"# Scorecard: {result.trace_id} ({result.score}/{result.max_score})",
        "",
        f"> Source: `{result.source}`",
        "",
        f"**{result.verdict_message}**",
        "",
        "| Check | Status | Notes |",
        "| --- | --- | --- |",
    ]
    for c in result.checks:
        status = "✓ pass" if c.passed else "△ missing"
        note = c.detail if c.passed else c.remediation
        lines.append(f"| {c.label} | {status} | {note} |")
    lines += [
        "",
        "_Heuristic/deterministic reviewability audit: checks whether a claim is reviewable, "
        "not whether the underlying engineering work is bug-free._",
        "",
    ]
    return "\n".join(lines)


def render_suite_markdown(results: list[EvaluationResult], target: str = "") -> str:
    counts = Counter(r.verdict for r in results)
    avg = sum(r.score for r in results) / len(results) if results else 0.0
    lines = ["# Agent Evaluation Harness — Suite Report", ""]
    if target:
        lines += [f"> Suite target: `{target}`", ""]
    lines += [
        f"- Traces evaluated: **{len(results)}**",
        f"- Average score: **{avg:.2f} / 5**",
        f"- Reviewable: **{counts['reviewable']}** | "
        f"Incomplete: **{counts['incomplete']}** | "
        f"Evidence missing: **{counts['success_claimed_evidence_missing']}** | "
        f"Contradicted: **{counts['claim_contradicts_evidence']}**",
        "",
        "| Trace | Score | Verdict | Missing Checks |",
        "| --- | --- | --- | --- |",
    ]
    for r in results:
        missing = ", ".join(c.key for c in r.checks if not c.passed) or "—"
        badge = VERDICT_BADGE.get(r.verdict, r.verdict)
        lines.append(f"| `{r.trace_id}` | {r.score}/{r.max_score} | {badge} | {missing} |")
    lines.append("")
    return "\n".join(lines)


def render_json(results: EvaluationResult | list[EvaluationResult]) -> str:
    if isinstance(results, list):
        counts = Counter(r.verdict for r in results)
        payload = {
            "total": len(results),
            "summary": dict(counts),
            "results": [r.to_dict() for r in results],
        }
    else:
        payload = results.to_dict()
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
