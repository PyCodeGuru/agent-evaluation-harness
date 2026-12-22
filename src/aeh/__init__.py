"""Agent Evaluation Harness — reviewability & claim-vs-evidence evaluation."""

from .evaluator import evaluate_trace
from .loader import TraceLoadError, load_trace
from .models import CheckResult, EvaluationResult, Trace, VerificationStep

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "CheckResult",
    "EvaluationResult",
    "Trace",
    "TraceLoadError",
    "VerificationStep",
    "evaluate_trace",
    "load_trace",
]
