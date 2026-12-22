# Claim-vs-Evidence Verification Methodology

## Why Reviewability Matters Before Correctness

AI coding and verification agents frequently fail in a subtle, high-cost way: they emit confident summaries (*"All checks are green, ready to merge"*) while omitting commands, exit codes, logs, or failing verification steps.

`agent-evaluation-harness` separates **reviewability auditing** from domain correctness:

1. **Deterministic first, LLM-judge second**: Before spending tokens on subjective LLM-as-Judge grading, verify deterministic facts — were evidence artifacts named, did a verification command actually execute, and did the latest exit code agree with the claim?
2. **Structured traces are authoritative**: In JSON traces, prose in `raw_text` cannot satisfy empty `evidence` or `verification` arrays.
3. **Chronological truthfulness**: A passing check (`exit_code: 0`) followed by a later failing check (`exit_code: 1`) contradicts a `claims_success: true` verdict. Conversely, a failing check followed by a fix and a later passing check (`exit_code: 0`) is valid.
4. **Explicit uncertainty**: Engineering verification is always bounded (corners skipped, sample counts, assumptions). Stating what was *not* checked is a required reviewability signal.

## The Five Reviewability Checks

| # | Check Key | Question Answered | Structured JSON Signal |
| --- | --- | --- | --- |
| 1 | `goal_stated` | What outcome was requested? | Non-empty `goal` |
| 2 | `evidence_named` | What artifact can a human open? | Non-empty `evidence` or OTel span `artifact`/`evidence` attributes |
| 3 | `verification_ran` | Did a check actually execute with observed output? | At least one `verification` step (or OTel span command) with `exit_code` or `output` |
| 4 | `uncertainty_stated` | What limits or unchecked boundaries exist? | Non-empty `uncertainties` |
| 5 | `next_step_clear` | Who does what next? | Non-empty `next_step` or `owner` |

## Verdict Decision Logic

```text
if claims_success and latest_coded_verification.exit_code != 0:
    -> claim_contradicts_evidence   (FAIL)
elif claims_success and not (evidence_named and verification_ran):
    -> success_claimed_evidence_missing   (FAIL)
elif score >= 4:
    -> reviewable   (PASS)
else:
    -> incomplete   (WARN)
```

## Regression Diffing Across Agent Versions

When iterating on prompts, models, or tool harnesses, run `aeh suite` on a fixed synthetic benchmark to produce `baseline.json` and `candidate.json`, then run:

```bash
aeh diff baseline.json candidate.json --fail-on-regression
```

Any trace whose verdict rank drops (`reviewable > incomplete > success_claimed_evidence_missing > claim_contradicts_evidence`) or whose score decreases is flagged as a **regression** and returns exit code `1`.

## Synthetic EDA Data Policy

All bundled EDA verification fixtures (`examples/eda_synthetic/`) are 100% synthetic (generic SPICE/ngspice decks, synthetic DRC/LVS/Monte Carlo logs). Never commit proprietary PDKs, customer netlists, or internal regression logs into public repositories.
