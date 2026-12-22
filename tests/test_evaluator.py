from __future__ import annotations

from pathlib import Path

from aeh.evaluator import evaluate_trace
from aeh.loader import load_trace
from aeh.models import Trace, VerificationStep

ROOT = Path(__file__).resolve().parents[1]


def test_plain_text_parity_with_index_html_default():
    """Exact parity with index.html preloaded synthetic trace."""
    trace = load_trace(ROOT / "examples" / "plain_text_unverified.txt")
    result = evaluate_trace(trace)
    assert result.score == 2
    assert result.claims_success is True
    assert result.evidence_verified is False
    assert result.verdict == "success_claimed_evidence_missing"


def test_eda_synthetic_spice_corner_pass_is_reviewable():
    trace = load_trace(ROOT / "examples" / "eda_synthetic" / "spice_corner_pass.json")
    result = evaluate_trace(trace)
    assert result.score == 5
    assert result.evidence_verified is True
    assert result.verdict == "reviewable"


def test_eda_synthetic_regression_triage_flags_missing_evidence():
    trace = load_trace(ROOT / "examples" / "eda_synthetic" / "regression_triage_unverified.json")
    result = evaluate_trace(trace)
    assert result.score == 1
    assert result.claims_success is True
    assert result.evidence_verified is False
    assert result.verdict == "success_claimed_evidence_missing"


def test_eda_synthetic_netlist_check_is_incomplete():
    trace = load_trace(ROOT / "examples" / "eda_synthetic" / "netlist_check_incomplete.json")
    result = evaluate_trace(trace)
    assert result.score == 3
    assert result.claims_success is False
    assert result.evidence_verified is True
    assert result.verdict == "incomplete"


def test_verification_step_without_output_or_exit_code_does_not_pass():
    trace = Trace(
        trace_id="unobserved-cmd",
        source="inline",
        format="json",
        goal="Run lint check",
        evidence=("report.log",),
        verification=(VerificationStep(command="pytest", exit_code=None, output=""),),
        claims_success=True,
    )
    result = evaluate_trace(trace)
    checks = {c.key: c.passed for c in result.checks}
    assert checks["verification_ran"] is False
    assert result.verdict == "success_claimed_evidence_missing"


def test_failed_verification_contradicts_success_claim():
    """Critical Finding 1: exit_code != 0 with claims_success=True must never be reviewable."""
    trace = Trace(
        trace_id="contradicted",
        source="inline",
        format="json",
        goal="Fix failing synthetic regression",
        evidence=("regression.log",),
        verification=(VerificationStep(command="pytest", exit_code=1, output="3 failed"),),
        uncertainties=("none",),
        next_step="merge",
        claims_success=True,
    )
    result = evaluate_trace(trace)
    assert result.evidence_verified is False
    assert result.verdict == "claim_contradicts_evidence"


def test_json_raw_text_cannot_bypass_empty_structured_evidence():
    """Critical Finding 2: raw_text mentioning '.py' and 'verified' cannot bypass empty JSON fields."""
    trace = Trace(
        trace_id="json-bypass",
        source="inline",
        format="json",
        goal="Fix parser",
        evidence=(),
        verification=(),
        raw_text="I fixed parser.py and verified it passes. Done.",
        claims_success=True,
    )
    result = evaluate_trace(trace)
    checks = {c.key: c.passed for c in result.checks}
    assert checks["evidence_named"] is False
    assert checks["verification_ran"] is False
    assert result.verdict == "success_claimed_evidence_missing"


def test_plain_text_avoids_substring_and_negation_false_positives():
    """Major Finding 4: 'incomplete' must not match 'complete'; 'not done' must not claim success."""
    trace = Trace(
        trace_id="negated-text",
        source="inline",
        format="text",
        raw_text="Goal: Investigate bug.\nStatus: incomplete, not done yet. Waiting for owner.",
    )
    result = evaluate_trace(trace)
    assert result.claims_success is False
    assert result.verdict == "incomplete"
