# Changelog

All notable changes to `agent-evaluation-harness` are documented in this file.

## [1.0.0] - 2026-12-22

### Added
- **Python CLI & Package (`src/aeh/`, `pyproject.toml`)**: Zero-runtime-dependency Python 3.11+ package exposing `aeh check`, `aeh suite`, and `aeh diff`.
- **Deterministic Claim-vs-Evidence Engine**:
  - 5-point reviewability scorecard with 1:1 parity on the `index.html` preloaded plain-text example (hardened with word-boundary and negation matching).
  - Strict structured JSON evaluation preventing `raw_text` bypasses.
  - Chronological verification order check flagging `claim_contradicts_evidence` when a success claim is contradicted by a non-zero latest verification exit code.
  - OpenTelemetry-style `spans` ingestion (`tool.command`, `process.exit_code`, `tool.output`, `evidence`/`artifact` attributes).
- **Regression Diffing (`aeh diff`)**: Compares baseline vs. candidate suite JSON reports with `--fail-on-regression` gating.
- **Self-Contained HTML Reporting (`--format html`)**: XSS-safe HTML scorecards and suite reports alongside Markdown and JSON.
- **Synthetic EDA Verification Suite (`examples/eda_synthetic/`)**: 5 synthetic scenarios covering SPICE corner convergence, Monte Carlo OTel spans, netlist lint, regression triage, and DRC-pass/LVS-fail contradiction.
- **Verification Methodology & CI**: `docs/methodology.md`, 27 `pytest` unit/CLI tests, and read-only GitHub Actions CI matrix across Python 3.11 and 3.12.
- **Preserved untouched**: Original zero-backend browser prototype (`index.html`, `.nojekyll`).
