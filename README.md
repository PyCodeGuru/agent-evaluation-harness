# Agent Evaluation Harness

Paste an agent task trace, get a 5-point reviewability scorecard:
goal stated, evidence named, verification actually ran, uncertainty
stated, next step / owner clear.

It flags the classic failure mode: **success claimed, evidence missing.**

- Runs entirely in your browser — nothing is uploaded, no network calls.
- The preloaded example is synthetic. Use synthetic or public traces only.
- Heuristic check: it audits whether a trace is *reviewable*, not whether
  the underlying work is correct.

Built for Merry Shipmas (Open build). One static page: `index.html`.
