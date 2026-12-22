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
    assert result.score == 2  # Goal is stated + Evidence (.py) is named; verification missing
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
