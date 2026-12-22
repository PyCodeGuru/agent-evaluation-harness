from __future__ import annotations

import json
from pathlib import Path

from aeh.cli import main
from aeh.diff import diff_suites
from aeh.evaluator import evaluate_trace
from aeh.loader import load_trace
from aeh.models import Trace, VerificationStep
from aeh.report import render_single_html, render_suite_html

ROOT = Path(__file__).resolve().parents[1]
EDA_DIR = ROOT / "examples" / "eda_synthetic"


def test_chronological_pass_then_fail_contradicts_success_claim():
    trace = load_trace(EDA_DIR / "drc_lvs_contradicted.json")
    result = evaluate_trace(trace)
    assert result.score == 5
    assert result.evidence_verified is False
    assert result.verdict == "claim_contradicts_evidence"
    assert "exit code 1" in result.verdict_message


def test_chronological_fail_then_pass_is_reviewable():
    trace = Trace(
        trace_id="fix-then-retest",
        source="inline",
        format="json",
        goal="Fix failing check",
        evidence=("retest.log",),
        verification=(
            VerificationStep(command="pytest", exit_code=1, output="1 failed"),
            VerificationStep(command="pytest", exit_code=0, output="1 passed"),
        ),
        uncertainties=("Only fast suite executed.",),
        next_step="Ready for review",
        owner="reviewer",
        claims_success=True,
    )
    result = evaluate_trace(trace)
    assert result.evidence_verified is True
    assert result.verdict == "reviewable"


def test_otel_spans_extract_verification_and_evidence():
    trace = load_trace(EDA_DIR / "mc_sweep_otel_pass.json")
    assert len(trace.evidence) == 3
    assert len(trace.verification) == 1
    assert trace.verification[0].exit_code == 0
    result = evaluate_trace(trace)
    assert result.score == 5
    assert result.verdict == "reviewable"


def test_html_reports_are_self_contained_and_escape_html():
    trace = Trace(
        trace_id="<script>alert(1)</script>",
        source="inline",
        format="json",
        goal="Verify <escaped> goal",
        evidence=("a.log",),
        verification=(VerificationStep(command="run", exit_code=0, output="ok"),),
        uncertainties=("none",),
        next_step="done",
        claims_success=True,
    )
    res = evaluate_trace(trace)
    single_html = render_single_html(res)
    assert "<!doctype html>" in single_html
    assert "<script>alert(1)</script>" not in single_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in single_html

    suite_html = render_suite_html([res], target="demo")
    assert "AEH Suite Report" in suite_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in suite_html


def test_diff_detects_regression_improvement_and_cli_exit_code(capsys, tmp_path: Path):
    base = tmp_path / "base.json"
    cand = tmp_path / "cand.json"
    base.write_text(
        json.dumps(
            {
                "total": 2,
                "results": [
                    {"trace_id": "t1", "score": 5, "verdict": "reviewable"},
                    {"trace_id": "t2", "score": 2, "verdict": "incomplete"},
                ],
            }
        ),
        encoding="utf-8",
    )
    cand.write_text(
        json.dumps(
            {
                "total": 2,
                "results": [
                    {"trace_id": "t1", "score": 3, "verdict": "claim_contradicts_evidence"},
                    {"trace_id": "t2", "score": 5, "verdict": "reviewable"},
                ],
            }
        ),
        encoding="utf-8",
    )

    diff = diff_suites(base, cand)
    assert len(diff.regressions) == 1
    assert diff.regressions[0].trace_id == "t1"
    assert len(diff.improvements) == 1
    assert diff.improvements[0].trace_id == "t2"

    rc_fail = main(["diff", str(base), str(cand), "--fail-on-regression"])
    out = capsys.readouterr().out
    assert rc_fail == 1
    assert "Regressions: **1**" in out

    # No regression when comparing identical reports
    rc_ok = main(["diff", str(base), str(base), "--fail-on-regression", "--format", "json"])
    payload = json.loads(capsys.readouterr().out)
    assert rc_ok == 0
    assert payload["regression_count"] == 0
