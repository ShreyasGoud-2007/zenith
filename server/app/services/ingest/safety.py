"""Ingest safety helpers: size cap, content sniffing, row/col caps, subprocess timeout."""

from __future__ import annotations

import csv
import multiprocessing
from dataclasses import dataclass
from pathlib import Path


class UploadSafetyError(ValueError):
    """Raised when a file fails pre-ingest structural or safety validation."""


class ParseTimeoutError(UploadSafetyError):
    """Raised when file parsing exceeds the configured timeout in a worker process."""


@dataclass(frozen=True)
class SafetyLimits:
    """Configurable upload and parsing safety bounds."""

    max_file_bytes: int = 104_857_600
    max_rows: int = 15_000_000
    max_cols: int = 64
    parse_timeout_seconds: float = 30.0


_DANGEROUS_MAGIC_PREFIXES: tuple[tuple[bytes, str], ...] = (
    (b"MZ", "Windows executable magic bytes (MZ)"),
    (b"\x7fELF", "ELF executable magic bytes"),
    (b"%PDF-", "PDF document magic bytes"),
    (b"PK\x03\x04", "ZIP archive magic bytes"),
    (b"\x89PNG", "PNG image magic bytes"),
    (b"\xff\xd8\xff", "JPEG image magic bytes"),
    (b"#!", "Script shebang header"),
)


def check_file_size(path: Path, max_file_bytes: int) -> int:
    """Verify file exists and does not exceed `max_file_bytes`, returning its byte size."""
    if not path.is_file():
        raise UploadSafetyError(f"Input path is not a regular file: {path.name}")
    size = path.stat().st_size
    if size == 0:
        raise UploadSafetyError(f"Input file '{path.name}' is empty (0 bytes).")
    if size > max_file_bytes:
        raise UploadSafetyError(
            f"Input file '{path.name}' size ({size} bytes) exceeds limit ({max_file_bytes} bytes)."
        )
    return size


def sniff_file_format(path: Path) -> str:
    """Inspect raw bytes (ignoring extension) and return `'parquet'`, `'tsv'`, or `'csv'`.

    Raises:
        UploadSafetyError: If content looks binary/corrupt/executable or unreadable as UTF-8.
    """
    with path.open("rb") as handle:
        head = handle.read(8192)
        if not head:
            raise UploadSafetyError(f"Input file '{path.name}' is empty.")

        for magic, label in _DANGEROUS_MAGIC_PREFIXES:
            if head.startswith(magic):
                raise UploadSafetyError(f"Rejected '{path.name}': detected {label}.")

        if head.startswith(b"PAR1"):
            file_size = path.stat().st_size
            if file_size < 12:
                raise UploadSafetyError(f"Corrupt Parquet file '{path.name}': too short.")
            handle.seek(file_size - 4)
            tail = handle.read(4)
            if tail != b"PAR1":
                raise UploadSafetyError(
                    f"Corrupt Parquet file '{path.name}': missing PAR1 footer magic bytes."
                )
            return "parquet"

        if b"\x00" in head:
            raise UploadSafetyError(
                f"Rejected '{path.name}': contains NUL bytes (binary/corrupt content)."
            )

        try:
            text_sample = head.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise UploadSafetyError(
                f"Rejected '{path.name}': invalid UTF-8 text content ({exc})."
            ) from None

        first_line = text_sample.splitlines()[0] if text_sample.splitlines() else ""
        if not first_line.strip():
            raise UploadSafetyError(f"Rejected '{path.name}': empty header line.")
        if "\t" in first_line and "," not in first_line:
            return "tsv"
        if "," in first_line:
            return "csv"
        if "\t" in first_line:
            return "tsv"
        raise UploadSafetyError(
            f"Rejected '{path.name}': could not sniff CSV/TSV delimiter or Parquet PAR1 header."
        )


def _subprocess_parse_check(
    path_str: str,
    detected_format: str,
    max_rows: int,
    max_cols: int,
    queue: multiprocessing.Queue[str | None],
) -> None:
    """Worker entrypoint executed in a separate spawned process to bound parse time."""
    path = Path(path_str)
    try:
        if detected_format == "parquet":
            import pyarrow.parquet as pq

            pf = pq.ParquetFile(path)
            num_cols = len(pf.schema_arrow)
            num_rows = pf.metadata.num_rows
            if num_cols == 0 or num_cols > max_cols:
                queue.put(f"Column count ({num_cols}) outside allowed bounds [1, {max_cols}].")
                return
            if num_rows > max_rows:
                queue.put(f"Row count ({num_rows}) exceeds limit ({max_rows}).")
                return
            # Read first row group to confirm payload decodes cleanly without corruption.
            if pf.num_row_groups > 0:
                pf.read_row_group(0)
            queue.put(None)
            return

        delimiter = "\t" if detected_format == "tsv" else ","
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            header = next(reader, None)
            if not header:
                queue.put("Missing header row.")
                return
            if len(header) > max_cols:
                queue.put(f"Column count ({len(header)}) exceeds limit ({max_cols}).")
                return
            for idx, _row in enumerate(reader, start=1):
                if idx > max_rows:
                    queue.put(f"Row count exceeds limit ({max_rows}).")
                    return
        queue.put(None)
    except Exception as exc:
        queue.put(f"Parse error in '{path.name}': {exc}")


def run_safe_parse_preflight(
    path: Path,
    limits: SafetyLimits,
    *,
    worker_delay_seconds: float = 0.0,
) -> str:
    """Run size check, content sniffing, and bounded subprocess parse check.

    Returns:
        Sniffed format (`'csv'`, `'tsv'`, or `'parquet'`).
    """
    check_file_size(path, limits.max_file_bytes)
    detected_format = sniff_file_format(path)

    ctx = multiprocessing.get_context("spawn")
    queue: multiprocessing.Queue[str | None] = ctx.Queue()
    if worker_delay_seconds > 0.0:
        proc = ctx.Process(
            target=_delayed_worker_for_test,
            args=(worker_delay_seconds, queue),
        )
    else:
        proc = ctx.Process(
            target=_subprocess_parse_check,
            args=(str(path), detected_format, limits.max_rows, limits.max_cols, queue),
        )
    proc.start()
    proc.join(timeout=limits.parse_timeout_seconds)
    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=2.0)
        raise ParseTimeoutError(
            f"Parsing '{path.name}' timed out after {limits.parse_timeout_seconds:.1f}s."
        )

    if queue.empty():
        if proc.exitcode != 0:
            raise UploadSafetyError(
                f"Parse worker exited abnormally (code {proc.exitcode}) on '{path.name}'."
            )
        return detected_format

    error_msg = queue.get_nowait()
    if error_msg is not None:
        raise UploadSafetyError(error_msg)
    return detected_format


def _delayed_worker_for_test(
    delay_seconds: float, queue: multiprocessing.Queue[str | None]
) -> None:
    """Top-level helper for testing subprocess timeout enforcement on Windows spawn."""
    import time

    time.sleep(delay_seconds)
    queue.put(None)
