"""Agent Evaluation Harness — reviewability & claim-vs-evidence evaluation."""

from .diff import SuiteDiff, TraceDelta, diff_suites
from .evaluator import evaluate_trace
from .loader import TraceLoadError, load_trace
from .models import CheckResult, EvaluationResult, Trace, VerificationStep

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "CheckResult",
    "EvaluationResult",
    "SuiteDiff",
    "Trace",
    "TraceDelta",
    "TraceLoadError",
    "VerificationStep",
    "diff_suites",
    "evaluate_trace",
    "load_trace",
]
