from __future__ import annotations

import json
from pathlib import Path

import pytest

from aeh.loader import discover_traces, load_trace

ROOT = Path(__file__).resolve().parents[1]


def test_load_plain_text_trace():
    trace = load_trace(ROOT / "examples" / "plain_text_unverified.txt")
    assert trace.format == "text"
    assert trace.trace_id == "plain_text_unverified"
    assert "export.py" in trace.raw_text


def test_load_structured_json_trace():
    trace = load_trace(ROOT / "examples" / "eda_synthetic" / "spice_corner_pass.json")
    assert trace.format == "json"
    assert trace.trace_id == "eda-syn-001-spice-corner-pass"
    assert len(trace.evidence) == 2
    assert len(trace.verification) == 1
    assert trace.verification[0].has_observed_result is True
    assert trace.claims_success is True


def test_load_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_trace(ROOT / "examples" / "does_not_exist.json")


def test_load_non_object_json_raises(tmp_path: Path):
    bad = tmp_path / "list.json"
    bad.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    with pytest.raises(ValueError, match="JSON trace must be an object"):
        load_trace(bad)


def test_discover_traces_finds_synthetic_eda_suite():
    paths = discover_traces(ROOT / "examples" / "eda_synthetic")
    names = [p.name for p in paths]
    assert names == [
        "netlist_check_incomplete.json",
        "regression_triage_unverified.json",
        "spice_corner_pass.json",
    ]
