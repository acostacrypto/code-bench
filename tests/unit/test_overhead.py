"""The overhead of Python is measured against speed_kem (CB-021)."""
import csv
import itertools
import json

import pytest

import overhead

SPEED_KEM = """Operation        | Iterations | Total time (s) | Time (us): mean | pop. stdev
---------------- | ----------:| --------------:| ---------------:| ----------:
ML-KEM-512                 |            |                |                 |
keygen                     |       5758 |          1.000 |          10.500 |      1.457
encaps                     |      33920 |          1.000 |          11.250 |      4.042
decaps                     |       2216 |          1.000 |          12.000 |      3.829
Ended at 2027-01-02 09:34:07
"""


def test_the_means_of_speed_kem_are_read():
    assert overhead.parse_speed_kem(SPEED_KEM) == {
        ("ML-KEM-512", "keygen"): 10.5,
        ("ML-KEM-512", "encaps"): 11.25,
        ("ML-KEM-512", "decaps"): 12.0,
    }


def test_python_times_only_the_calls():
    ticks = itertools.count(step=1000)  # every reading of the clock is 1 µs later
    oqs = overhead.kem.load_oqs()

    means = overhead.python_means(oqs, "ML-KEM-512", 5e-6, clock=lambda: next(ticks))

    assert means == {"keygen": 1.0, "encaps": 1.0, "decaps": 1.0}


def test_rounds_are_compared_in_pairs():
    base = {"family": "mlkem", "variant": "ML-KEM-512", "operation": "encaps"}
    samples = [{**base, "c_mean_us": c, "python_mean_us": p} for c, p in
               [(10, 12), (20, 30), (40, 44)]]

    (row,) = overhead.summarize(samples)

    assert (row["c_mean_us"], row["python_mean_us"], row["overhead_us"]) == (20, 30, 4)
    assert (row["overhead_pct"], row["overhead_pct_min"], row["overhead_pct_max"]) == (20, 10, 50)


def _fake_speed_kem(tmp_path, output):
    script = tmp_path / "speed_kem"
    script.write_text(f"#!/bin/sh\ncat <<'END'\n{output}END\n")
    script.chmod(0o755)
    return str(script)


def test_the_command_writes_the_table_and_the_rounds(tmp_path):
    out = tmp_path / "out"

    assert overhead.main([
        "--variant", "ML-KEM-512", "--duration", "1", "--rounds", "1",
        "--speed-kem", _fake_speed_kem(tmp_path, SPEED_KEM), "--out", str(out),
    ]) == 0

    rows = list(csv.DictReader((out / "overhead.csv").read_text().splitlines()))
    assert [(r["operation"], float(r["c_mean_us"])) for r in rows] == [
        ("keygen", 10.5), ("encaps", 11.25), ("decaps", 12.0)]
    assert all(float(r["python_mean_us"]) > 0 for r in rows)
    report = json.loads((out / "overhead.json").read_text())
    assert report["environment"]["liboqs"]["version"] == "0.17.0"
    assert len(report["samples"]) == 3


@pytest.mark.parametrize("arguments", [
    ["--speed-kem", "no-such-program"],
    ["--duration", "0"],
    ["--variant", "ML-KEM-512", "--speed-kem", "/bin/true"],
])
def test_the_command_fails_without_usable_measurements(arguments, tmp_path, capsys):
    assert overhead.main([*arguments, "--out", str(tmp_path / "out")]) == 2
    assert "overhead:" in capsys.readouterr().err
