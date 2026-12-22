"""Core data models for agent trace evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class VerificationStep:
    """One executed verification step recorded inside a structured trace."""

    command: str
    exit_code: int | None = None
    output: str = ""

    @property
    def has_observed_result(self) -> bool:
        """True when a command was run and produced an exit code or output."""
        return bool(self.command.strip()) and (
            self.exit_code is not None or bool(self.output.strip())
        )


@dataclass(frozen=True)
class Trace:
    """Normalized representation of a plain-text or structured JSON agent trace."""

    trace_id: str
    source: str
    format: str  # "text" | "json"
    raw_text: str = ""
    goal: str = ""
    evidence: tuple[str, ...] = ()
    verification: tuple[VerificationStep, ...] = ()
    uncertainties: tuple[str, ...] = ()
    next_step: str = ""
    owner: str = ""
    claims_success: bool | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CheckResult:
    """Result of a single reviewability check."""

    key: str
    label: str
    passed: bool
    remediation: str
    detail: str = ""


@dataclass(frozen=True)
class EvaluationResult:
    """Full 5-point reviewability scorecard and failure-mode verdict."""

    trace_id: str
    source: str
    score: int
    max_score: int
    verdict: str  # "reviewable" | "incomplete" | "success_claimed_evidence_missing"
    verdict_message: str
    claims_success: bool
    evidence_verified: bool
    checks: tuple[CheckResult, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "source": self.source,
            "score": self.score,
            "max_score": self.max_score,
            "verdict": self.verdict,
            "verdict_message": self.verdict_message,
            "claims_success": self.claims_success,
            "evidence_verified": self.evidence_verified,
            "checks": [asdict(c) for c in self.checks],
        }
