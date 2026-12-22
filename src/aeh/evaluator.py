"""Deterministic 5-point reviewability & claim-vs-evidence evaluator.

Ports the 5-check heuristic and verdict logic from ``index.html`` for
plain-text traces (hardened with word-boundary and simple-negation matching to
avoid false positives like ``"incomplete"`` matching ``"complete"`` or
``"not done"`` matching ``"done"``), and enforces strict structured checks for
JSON traces so ``raw_text`` prose cannot bypass empty structured evidence or
contradict a failing verification step.
"""

from __future__ import annotations

import re

from .models import CheckResult, EvaluationResult, Trace

GOAL_KEYWORDS = ("goal:", "task:", "objective")
EVIDENCE_KEYWORDS = (
    "http",
    "log",
    "output",
    "diff",
    "commit",
    "screenshot",
    "file:",
    ".py",
    ".md",
    ".json",
)
VERIFICATION_KEYWORDS = (
    "ran ",
    "executed",
    "verified",
    "test output",
    "exit code",
    "reproduced",
)
UNCERTAINTY_KEYWORDS = (
    "uncertain",
    "not checked",
    "limitation",
    "risk",
    "unknown",
    "assumption",
)
NEXT_STEP_KEYWORDS = ("next:", "next step", "owner", "reviewer", "follow-up", "todo")
SUCCESS_CLAIM_KEYWORDS = (
    "done",
    "passes",
    "passed",
    "green",
    "fixed",
    "ready to merge",
    "complete",
)


def _keyword_matches(text_lower: str, keyword: str, *, reject_negated: bool = False) -> bool:
    """Match keyword using word boundaries for alphanumeric edges."""
    escaped = re.escape(keyword)
    prefix = r"\b" if keyword[0].isalnum() else ""
    suffix = r"\b" if keyword[-1].isalnum() else ""
    pattern = f"{prefix}{escaped}{suffix}"
    for m in re.finditer(pattern, text_lower):
        if reject_negated:
            window = text_lower[max(0, m.start() - 16) : m.start()]
            if re.search(r"\b(?:not|never|isn't|aren't|haven't|hasn't|didn't)\s+$", window):
                continue
        return True
    return False


def _has_any(text_lower: str, keywords: tuple[str, ...], *, reject_negated: bool = False) -> bool:
    return any(_keyword_matches(text_lower, kw, reject_negated=reject_negated) for kw in keywords)


def evaluate_trace(trace: Trace) -> EvaluationResult:
    """Evaluate a normalized Trace and return a 5-point scorecard and verdict."""
    text_lower = trace.raw_text.lower()
    observed_steps = [s for s in trace.verification if s.has_observed_result]
    failed_steps = [s for s in observed_steps if s.exit_code is not None and s.exit_code != 0]
    passing_steps = [s for s in observed_steps if s.exit_code == 0]

    if trace.format == "json":
        # Structured JSON traces use authoritative structured fields (no raw_text bypass).
        goal_ok = bool(trace.goal)
        evidence_ok = bool(trace.evidence)
        verification_ok = bool(observed_steps)
        uncertainty_ok = bool(trace.uncertainties)
        next_step_ok = bool(trace.next_step or trace.owner)
        claims_success = (
            trace.claims_success
            if trace.claims_success is not None
            else _has_any(text_lower, SUCCESS_CLAIM_KEYWORDS, reject_negated=True)
        )
    else:
        goal_ok = _has_any(text_lower, GOAL_KEYWORDS)
        evidence_ok = _has_any(text_lower, EVIDENCE_KEYWORDS)
        verification_ok = _has_any(text_lower, VERIFICATION_KEYWORDS)
        uncertainty_ok = _has_any(text_lower, UNCERTAINTY_KEYWORDS)
        next_step_ok = _has_any(text_lower, NEXT_STEP_KEYWORDS)
        claims_success = _has_any(text_lower, SUCCESS_CLAIM_KEYWORDS, reject_negated=True)

    checks = (
        CheckResult(
            key="goal_stated",
            label="Goal is stated",
            passed=goal_ok,
            remediation="Add one line: what outcome was requested.",
            detail=trace.goal if trace.goal else "",
        ),
        CheckResult(
            key="evidence_named",
            label="Evidence is linked or named",
            passed=evidence_ok,
            remediation="Name the artifact a reviewer can open (log, diff, output, link).",
            detail=", ".join(trace.evidence) if trace.evidence else "",
        ),
        CheckResult(
            key="verification_ran",
            label="A verification step actually ran",
            passed=verification_ok,
            remediation="“It passes” is a claim. Show the command and its output.",
            detail=f"{len(observed_steps)} observed step(s)" if observed_steps else "",
        ),
        CheckResult(
            key="uncertainty_stated",
            label="Uncertainty / limits are stated",
            passed=uncertainty_ok,
            remediation="Say what was not checked, so the reader knows the boundary.",
            detail="; ".join(trace.uncertainties) if trace.uncertainties else "",
        ),
        CheckResult(
            key="next_step_clear",
            label="Next step / owner is clear",
            passed=next_step_ok,
            remediation="End with who does what next.",
            detail=" / ".join(p for p in (trace.next_step, trace.owner) if p),
        ),
    )

    score = sum(1 for c in checks if c.passed)
    contradicted = claims_success and bool(failed_steps) and not bool(passing_steps)
    evidence_verified = evidence_ok and verification_ok and not contradicted

    if contradicted:
        verdict = "claim_contradicts_evidence"
        verdict_message = (
            "Verdict: success claimed, but verification failed (non-zero exit code). "
            "Do not trust this trace — inspect the failing output first."
        )
    elif claims_success and not evidence_verified:
        verdict = "success_claimed_evidence_missing"
        verdict_message = (
            "Verdict: success claimed, evidence missing. "
            "Do not trust this trace yet — ask for the verification output first."
        )
    elif score >= 4:
        verdict = "reviewable"
        verdict_message = "Verdict: reviewable. A human can check this claim."
    else:
        verdict = "incomplete"
        verdict_message = "Verdict: incomplete. Fill the gaps below before relying on it."

    return EvaluationResult(
        trace_id=trace.trace_id,
        source=trace.source,
        score=score,
        max_score=len(checks),
        verdict=verdict,
        verdict_message=verdict_message,
        claims_success=claims_success,
        evidence_verified=evidence_verified,
        checks=checks,
    )
