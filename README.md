# Agent Evaluation Harness

Deterministic reviewability and **claim-vs-evidence** evaluation harness for engineering and EDA agent traces.

Given a plain-text or structured JSON agent trace, it produces a 5-point reviewability scorecard:

1. **Goal is stated**
2. **Evidence is linked or named**
3. **A verification step actually ran** (command + observed exit code / output)
4. **Uncertainty / limits are stated**
5. **Next step / owner is clear**

### Verdicts

- `reviewable` — Score ≥ 4/5 and no unverified or contradicted success claim.
- `incomplete` — Score < 4/5 without a false success claim.
- `success_claimed_evidence_missing` — Agent claims success without named evidence and an observed verification step.
- `claim_contradicts_evidence` — Agent claims success while observed verification steps failed with a non-zero exit code.

### CLI Exit Codes

- `0` — Evaluation completed (and in `--strict` mode, every trace is `reviewable`).
- `1` — `--strict` mode failed because one or more traces are not `reviewable`.
- `2` — Input or usage error (missing file, malformed JSON, unsupported extension, non-UTF-8 file, or empty suite directory).

> **Scope & Safety**: All bundled examples (including synthetic EDA verification traces) are 100% synthetic. Never pass confidential or proprietary traces into public repositories. This tool audits whether a trace is *reviewable*, not whether the underlying engineering work is bug-free.

---

## Python CLI Quickstart

Requires Python 3.11+ (zero runtime dependencies):

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

Evaluate a single trace (plain text or structured JSON):

```bash
# Plain-text trace (matches index.html preloaded example)
.venv/bin/aeh check examples/plain_text_unverified.txt

# Synthetic EDA corner-convergence trace (strict mode exits 0 when reviewable)
.venv/bin/aeh check examples/eda_synthetic/spice_corner_pass.json --strict

# JSON output for CI or downstream pipelines
.venv/bin/aeh check examples/eda_synthetic/regression_triage_unverified.json --format json
```

Evaluate a directory suite of synthetic EDA traces:

```bash
.venv/bin/aeh suite examples/eda_synthetic
```

Run the `pytest` suite:

```bash
.venv/bin/pytest -v
```

---

## Browser Prototype (Zero-Backend)

The original single-page browser prototype (`index.html`) is preserved untouched:

- Runs entirely in your browser — nothing is uploaded, no network calls.
- Preloaded example is synthetic.
- Built for Merry Shipmas (Open build).
