"""Write and read a run: samples.csv plus run.json.

Every value is checked against the schema before it is written, so keys,
ciphertexts and secrets cannot end up on disk.
"""
import csv
import json
import secrets
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from codebench.bench import OPERATIONS, Sample
from codebench.registry import FAMILIES, VARIANTS

SCHEMA_VERSION = 1
COLUMNS = ("run_id", "family", "variant", "operation", "iteration", "elapsed_ns", "ok")
_ALLOWED = {
    "family": set(FAMILIES),
    "variant": {v.name for v in VARIANTS},
    "operation": set(OPERATIONS),
}


class InvalidRunError(ValueError):
    """A run does not follow the schema or was not finished."""


def _row(run_id: str, sample: Sample) -> list:
    for field, allowed in _ALLOWED.items():
        value = getattr(sample, field)
        if type(value) is not str or value not in allowed:
            raise InvalidRunError(f"invalid {field}")
    for field in ("iteration", "elapsed_ns"):
        value = getattr(sample, field)
        if type(value) is not int or value < 0:
            raise InvalidRunError(f"invalid {field}")
    if type(sample.ok) is not bool:
        raise InvalidRunError("invalid ok")
    return [run_id, sample.family, sample.variant, sample.operation, sample.iteration,
            sample.elapsed_ns, "true" if sample.ok else "false"]


def _write_metadata(directory: Path, metadata: dict) -> None:
    (directory / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")


def write_run(
    directory: Path,
    samples: Iterable[Sample],
    parameters: dict,
    environment: dict,
    conditions: str | None = None,
) -> str:
    """Write a new run into `directory`, which must not exist. Return its id."""
    directory = Path(directory)
    directory.mkdir(parents=True)
    now = datetime.now(UTC)
    run_id = f"{now:%Y%m%dT%H%M%SZ}-{secrets.token_hex(4)}"
    metadata = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "created_utc": now.isoformat(timespec="seconds"),
        "complete": False,
        "sample_count": 0,
        "parameters": parameters,
        "conditions": conditions,
        "environment": environment,
    }
    _write_metadata(directory, metadata)

    count = 0
    with open(directory / "samples.csv", "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        for sample in samples:
            writer.writerow(_row(run_id, sample))
            count += 1

    _write_metadata(directory, {**metadata, "complete": True, "sample_count": count})
    return run_id


def read_run(directory: Path) -> tuple[dict, list[Sample]]:
    """Return the metadata and samples of a finished run."""
    directory = Path(directory)
    metadata = json.loads((directory / "run.json").read_text())
    if metadata.get("schema_version") != SCHEMA_VERSION:
        raise InvalidRunError("unsupported schema_version")
    if not metadata.get("complete"):
        raise InvalidRunError("incomplete run")

    with open(directory / "samples.csv", newline="") as handle:
        reader = csv.reader(handle)
        if tuple(next(reader, ())) != COLUMNS:
            raise InvalidRunError("unexpected columns")
        samples = []
        for _, family, variant, operation, iteration, elapsed, ok in reader:
            if ok not in ("true", "false"):
                raise InvalidRunError("invalid ok")
            samples.append(
                Sample(family, variant, operation, int(iteration), int(elapsed), ok == "true")
            )
    if len(samples) != metadata.get("sample_count"):
        raise InvalidRunError("sample_count does not match samples.csv")
    return metadata, samples
