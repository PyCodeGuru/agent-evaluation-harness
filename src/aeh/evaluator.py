"""Deterministic 5-point reviewability & claim-vs-evidence evaluator.

Ports the exact 5-check heuristic and verdict logic from ``index.html`` for
plain-text traces, and extends it with structured field verification for JSON
traces (including synthetic EDA verification scenarios).
"""

from __future__ import annotations

from .models import CheckResult, EvaluationResult, Trace

# Keyword sets kept in parity with index.html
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


def _has_any(text_lower: str, keywords: tuple[str, ...]) -> bool:
    return any(w in text_lower for w in keywords)


def evaluate_trace(trace: Trace) -> EvaluationResult:
    """Evaluate a normalized Trace and return a 5-point scorecard and verdict."""
    text_lower = trace.raw_text.lower()

    if trace.format == "json":
        goal_ok = bool(trace.goal) or _has_any(text_lower, GOAL_KEYWORDS)
        evidence_ok = bool(trace.evidence) or _has_any(text_lower, EVIDENCE_KEYWORDS)
        observed_steps = [s for s in trace.verification if s.has_observed_result]
        verification_ok = bool(observed_steps) or _has_any(text_lower, VERIFICATION_KEYWORDS)
        uncertainty_ok = bool(trace.uncertainties) or _has_any(text_lower, UNCERTAINTY_KEYWORDS)
        next_step_ok = bool(trace.next_step or trace.owner) or _has_any(
            text_lower, NEXT_STEP_KEYWORDS
        )
        claims_success = (
            trace.claims_success
            if trace.claims_success is not None
            else _has_any(text_lower, SUCCESS_CLAIM_KEYWORDS)
        )
    else:
        goal_ok = _has_any(text_lower, GOAL_KEYWORDS)
        evidence_ok = _has_any(text_lower, EVIDENCE_KEYWORDS)
        verification_ok = _has_any(text_lower, VERIFICATION_KEYWORDS)
        uncertainty_ok = _has_any(text_lower, UNCERTAINTY_KEYWORDS)
        next_step_ok = _has_any(text_lower, NEXT_STEP_KEYWORDS)
        claims_success = _has_any(text_lower, SUCCESS_CLAIM_KEYWORDS)
        observed_steps = []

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
    evidence_verified = evidence_ok and verification_ok

    if claims_success and not evidence_verified:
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
