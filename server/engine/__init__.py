"""Pure, deterministic detection engine package.

Invariants:
    Must never import from `app`, perform I/O, or read wall-clock time.
"""
from engine.config import EngineConfig
from engine.errors import DataQualityError
from engine.features import ObservationMatrices, build_matrices, compute_rate, compute_run
from engine.loader import QuarantineReport, load_csv, load_parquet
from engine.scorer import ScoredCandidate, build_submission, score_all

__all__ = [
    "EngineConfig",
    "DataQualityError",
    "QuarantineReport",
    "load_csv",
    "load_parquet",
    "ObservationMatrices",
    "build_matrices",
    "compute_run",
    "compute_rate",
    "ScoredCandidate",
    "score_all",
    "build_submission",
]
