from __future__ import annotations

import json
from pathlib import Path

from aeh.cli import main

ROOT = Path(__file__).resolve().parents[1]
EDA_DIR = ROOT / "examples" / "eda_synthetic"


def test_cli_check_markdown_and_strict_exit_codes(capsys):
    rc_pass = main(["check", str(EDA_DIR / "spice_corner_pass.json"), "--strict"])
    out_pass = capsys.readouterr().out
    assert rc_pass == 0
    assert "5/5" in out_pass
    assert "Verdict: reviewable." in out_pass

    rc_fail = main(["check", str(EDA_DIR / "regression_triage_unverified.json"), "--strict"])
    out_fail = capsys.readouterr().out
    assert rc_fail == 1
    assert "success claimed, evidence missing" in out_fail


def test_cli_check_json_format(capsys):
    rc = main(["check", str(ROOT / "examples" / "plain_text_unverified.txt"), "--format", "json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["score"] == 2
    assert payload["verdict"] == "success_claimed_evidence_missing"


def test_cli_suite_evaluates_all_synthetic_eda_traces(capsys, tmp_path: Path):
    out_file = tmp_path / "suite.md"
    rc = main(["suite", str(EDA_DIR), "-o", str(out_file)])
    assert rc == 0
    report = out_file.read_text(encoding="utf-8")
    assert "Traces evaluated: **5**" in report
    assert "eda-syn-001-spice-corner-pass" in report
    assert "eda-syn-002-regression-triage-unverified" in report
    assert "eda-syn-003-netlist-check-incomplete" in report
    assert "eda-syn-004-drc-lvs-contradicted" in report
    assert "eda-syn-005-mc-sweep-otel-pass" in report

    html_file = tmp_path / "suite.html"
    assert main(["suite", str(EDA_DIR), "--format", "html", "-o", str(html_file)]) == 0
    assert "<!doctype html>" in html_file.read_text(encoding="utf-8")

    rc_strict = main(["suite", str(EDA_DIR), "--strict", "--format", "json"])
    assert rc_strict == 1
    summary = json.loads(capsys.readouterr().out)["summary"]
    assert summary == {
        "claim_contradicts_evidence": 1,
        "incomplete": 1,
        "reviewable": 2,
        "success_claimed_evidence_missing": 1,
    }


def test_cli_input_errors_return_exit_code_2_without_traceback(capsys, tmp_path: Path):
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{broken", encoding="utf-8")
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    for argv in [
        ["check", str(bad_json)],
        ["check", str(tmp_path / "missing.json")],
        ["check", str(empty_dir)],
        ["suite", str(empty_dir)],
        ["suite", str(empty_dir), "--strict"],
    ]:
        rc = main(argv)
        captured = capsys.readouterr()
        assert rc == 2, argv
        assert captured.err.startswith("aeh: error:"), captured.err
