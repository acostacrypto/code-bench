"""CSV/JSON output (FR-04, NFR-03)."""
import csv
import json

import pytest

from codebench import bench, results

SAMPLES = [
    bench.Sample("mlkem", "ML-KEM-512", "keygen", 0, 1200, True),
    bench.Sample("bike", "BIKE-L1", "decaps", 1, 3400, False),
]
PARAMETERS = {"iterations": 2, "warmup": 1, "seed": 7, "families": ["mlkem", "bike"]}
ENVIRONMENT = {"liboqs": "0.17.0"}


def write(path, samples=SAMPLES, **kwargs):
    return results.write_run(path, samples, PARAMETERS, ENVIRONMENT, **kwargs)


def test_csv_has_the_documented_columns(tmp_path):
    run_id = write(tmp_path / "run")

    with open(tmp_path / "run" / "samples.csv", newline="") as handle:
        rows = list(csv.reader(handle))

    assert rows == [
        ["run_id", "family", "variant", "operation", "iteration", "elapsed_ns", "ok"],
        [run_id, "mlkem", "ML-KEM-512", "keygen", "0", "1200", "true"],
        [run_id, "bike", "BIKE-L1", "decaps", "1", "3400", "false"],
    ]


def test_metadata(tmp_path):
    run_id = write(tmp_path / "run", conditions="mains power")

    metadata = json.loads((tmp_path / "run" / "run.json").read_text())

    assert metadata.pop("created_utc").endswith("+00:00")
    assert metadata == {
        "schema_version": 1,
        "run_id": run_id,
        "complete": True,
        "sample_count": 2,
        "parameters": PARAMETERS,
        "conditions": "mains power",
        "environment": ENVIRONMENT,
    }


def test_read_back(tmp_path):
    write(tmp_path / "run")

    metadata, samples = results.read_run(tmp_path / "run")

    assert samples == SAMPLES
    assert metadata["sample_count"] == 2


def test_existing_run_is_never_overwritten(tmp_path):
    write(tmp_path / "run")
    before = (tmp_path / "run" / "samples.csv").read_bytes()

    with pytest.raises(FileExistsError):
        write(tmp_path / "run")
    assert (tmp_path / "run" / "samples.csv").read_bytes() == before


def test_interrupted_run_is_rejected_on_read(tmp_path):
    def interrupted():
        yield SAMPLES[0]
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        write(tmp_path / "run", interrupted())
    with pytest.raises(results.InvalidRunError, match="incomplete"):
        results.read_run(tmp_path / "run")


def test_truncated_samples_are_rejected_on_read(tmp_path):
    write(tmp_path / "run")
    path = tmp_path / "run" / "samples.csv"
    path.write_text("\n".join(path.read_text().splitlines()[:-1]) + "\n")

    with pytest.raises(results.InvalidRunError, match="sample_count"):
        results.read_run(tmp_path / "run")


@pytest.mark.parametrize(
    "field, value",
    [
        ("variant", b"\x00secret"),
        ("variant", "not-a-kem"),
        ("operation", "export"),
        ("elapsed_ns", b"key"),
        ("elapsed_ns", -1),
        ("ok", "yes"),
    ],
)
def test_values_outside_the_schema_are_never_written(tmp_path, field, value):
    bad = bench.Sample(**{**vars(SAMPLES[0]), field: value})

    with pytest.raises(results.InvalidRunError, match=field):
        write(tmp_path / "run", [bad])


def test_corrupt_ok_value_is_rejected_on_read(tmp_path):
    write(tmp_path / "run")
    path = tmp_path / "run" / "samples.csv"
    path.write_text(path.read_text().replace(",true\n", ",yes\n"))

    with pytest.raises(results.InvalidRunError, match="ok"):
        results.read_run(tmp_path / "run")
