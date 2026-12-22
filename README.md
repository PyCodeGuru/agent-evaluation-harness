# Agent Evaluation Harness

[![CI](https://github.com/PyCodeGuru/agent-evaluation-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/PyCodeGuru/agent-evaluation-harness/actions/workflows/ci.yml)

Deterministic reviewability and **claim-vs-evidence** evaluation harness for engineering and EDA agent traces — zero runtime dependencies, Python 3.11+, plus a preserved zero-backend browser prototype.

```mermaid
flowchart LR
    T["Agent Trace<br/>(Plain Text / JSON / OTel Spans)"] --> L["aeh.loader<br/>Schema & Span Extraction"]
    L --> E["aeh.evaluator<br/>5-Point Scorecard + Chronological Check"]
    E --> R["aeh.report<br/>Markdown / JSON / HTML"]
    R --> D["aeh.diff<br/>Baseline vs Candidate Regression Gate"]
```

## What It Catches

Given a plain-text, structured JSON, or OpenTelemetry-style (`spans`) agent trace, `aeh` scores 5 deterministic reviewability dimensions and flags two high-risk failure modes:

| Verdict | Meaning | `--strict` Exit |
| --- | --- | ---: |
| `reviewable` | Score ≥ 4/5 and no unverified or contradicted success claim | `0` |
| `incomplete` | Score < 4/5 without a false success claim | `1` |
| `success_claimed_evidence_missing` | Claims success without named evidence and an observed verification step | `1` |
| `claim_contradicts_evidence` | Claims success while the latest verification step exited non-zero | `1` |

See [docs/methodology.md](docs/methodology.md) for the full Claim-vs-Evidence specification.

---

## Quickstart

Requires Python 3.11+ (zero runtime dependencies):

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -v
```

### 1. Audit a Single Trace (`aeh check`)

```bash
# Plain-text trace (matches index.html preloaded example)
.venv/bin/aeh check examples/plain_text_unverified.txt

# Synthetic EDA corner-convergence trace (strict mode exits 0)
.venv/bin/aeh check examples/eda_synthetic/spice_corner_pass.json --strict

# OpenTelemetry-style span trace (strict mode exits 0)
.venv/bin/aeh check examples/eda_synthetic/mc_sweep_otel_pass.json --strict

# Export self-contained HTML scorecard
.venv/bin/aeh check examples/eda_synthetic/drc_lvs_contradicted.json --format html -o scorecard.html
```

### 2. Evaluate the Synthetic EDA Suite (`aeh suite`)

```bash
.venv/bin/aeh suite examples/eda_synthetic
.venv/bin/aeh suite examples/eda_synthetic --format html -o suite-report.html
.venv/bin/aeh suite examples/eda_synthetic --format json -o baseline.json
```

Bundled 100% synthetic EDA scenarios (`examples/eda_synthetic/`):

| Trace | Scenario | Expected Verdict |
| --- | --- | --- |
| `spice_corner_pass.json` | TT/FF/SS DC OP convergence with logs & bounds | `reviewable` (5/5) |
| `mc_sweep_otel_pass.json` | 100-sample Monte Carlo sweep via OTel `spans` | `reviewable` (5/5) |
| `netlist_check_incomplete.json` | Floating-node lint report missing next step/limits | `incomplete` (3/5) |
| `regression_triage_unverified.json` | Claims timing regressions fixed with zero evidence | `success_claimed_evidence_missing` (1/5) |
| `drc_lvs_contradicted.json` | DRC passes (`0`) then LVS fails (`1`), still claims success | `claim_contradicts_evidence` (5/5) |

### 3. Regression Gate Across Agent Versions (`aeh diff`)

```bash
.venv/bin/aeh diff baseline.json candidate.json --fail-on-regression
```

### CLI Exit Codes

- `0` — Completed with no `--strict` or `--fail-on-regression` failures.
- `1` — `--strict` verdict failure or `--fail-on-regression` detected a regression.
- `2` — Input/usage error (missing file, malformed JSON, unsupported extension, non-UTF-8 file, or empty suite).

---

## Browser Prototype (Zero-Backend Demo)

The original single-page browser prototype (`index.html`, live via GitHub Pages) is preserved untouched:

- Runs entirely in your browser — nothing is uploaded, no network calls.
- Preloaded example is synthetic.

> **Data Safety**: All bundled examples are 100% synthetic. Never commit proprietary PDKs, customer netlists, or confidential logs to public repositories.
