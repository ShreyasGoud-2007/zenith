"""Safe, idempotent data ingest pipeline and adapter registry."""

from app.services.ingest.pipeline import (
    IngestOutcome,
    QualityGateError,
    ingest_file,
)
from app.services.ingest.registry import (
    AdapterRegistry,
    CanonicalTabularAdapter,
    IngestAdapter,
    SchemaMap,
    create_default_registry,
    load_schema_map,
)
from app.services.ingest.safety import (
    ParseTimeoutError,
    UploadSafetyError,
)

__all__ = [
    "AdapterRegistry",
    "CanonicalTabularAdapter",
    "IngestAdapter",
    "IngestOutcome",
    "ParseTimeoutError",
    "QualityGateError",
    "SchemaMap",
    "UploadSafetyError",
    "create_default_registry",
    "ingest_file",
    "load_schema_map",
]
