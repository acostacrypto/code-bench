"""Statistics over one or more runs (FR-05, AC-4.1)."""
import pytest

import stats
from codebench import results
from codebench.bench import Sample

ENVIRONMENT = {
    "liboqs": {"version": "0.17.0", "commit": "abc"},
    "cpu": {"model": "Example"},
    "architecture": "x86_64",
    "repository_commit": "def",
}
PARAMETERS = {"iterations": 5, "warmup": 0, "seed": 1, "variants": ["ML-KEM-512"]}


def write(path, times, ok=None, environment=ENVIRONMENT, parameters=PARAMETERS):
    ok = ok or [True] * len(times)
    samples = [Sample("mlkem", "ML-KEM-512", "decaps", i, ns, good)
               for i, (ns, good) in enumerate(zip(times, ok, strict=True))]
    results.write_run(path, samples, parameters, environment)
    return path


def row(*paths, **kwargs):
    (only,) = stats.summarize(stats.load_runs(paths), resamples=500, **kwargs)
    return only


def test_median_iqr_and_interval_in_microseconds(tmp_path):
    result = row(write(tmp_path / "a", [1000, 2000, 3000, 4000, 100000]))

    assert (result["variant"], result["operation"], result["family"]) == (
        "ML-KEM-512", "decaps", "mlkem")
    assert (result["n"], result["failures"], result["median_us"]) == (5, 0, 3.0)
    assert (result["q1_us"], result["q3_us"]) == (2.0, 4.0)
    assert 1.0 <= result["ci_low_us"] <= 3.0 <= result["ci_high_us"] <= 100.0


def test_interval_is_reproducible(tmp_path):
    path = write(tmp_path / "a", [1000, 1500, 3000, 3100, 9000, 9500, 12000])

    assert row(path) == row(path)


def test_failed_samples_are_counted_and_left_out_of_the_times(tmp_path):
    result = row(write(tmp_path / "a", [1000, 1000, 9_000_000], ok=[True, True, False]))

    assert (result["n"], result["failures"], result["median_us"]) == (2, 1, 1.0)


def test_sessions_are_pooled_and_their_spread_reported(tmp_path):
    result = row(write(tmp_path / "a", [1000] * 5), write(tmp_path / "b", [1200] * 5))

    assert result["session_medians_us"] == [1.0, 1.2]
    assert result["session_spread_pct"] == pytest.approx(100 * 0.2 / 1.1)
    assert (result["n"], result["median_us"]) == (10, 1.1)


@pytest.mark.parametrize(
    "change",
    [
        {"environment": {**ENVIRONMENT, "cpu": {"model": "Other"}}},
        {"environment": {**ENVIRONMENT, "liboqs": {"version": "0.16.0", "commit": "x"}}},
        {"environment": {**ENVIRONMENT, "repository_commit": "other"}},
        {"parameters": {**PARAMETERS, "iterations": 9}},
    ],
)
def test_runs_that_are_not_comparable_are_rejected(tmp_path, change):
    paths = [write(tmp_path / "a", [1000]), write(tmp_path / "b", [1000], **change)]

    with pytest.raises(stats.MixedRunsError):
        stats.load_runs(paths)


def test_no_runs():
    with pytest.raises(ValueError, match="no runs"):
        stats.load_runs([])


def test_runs_of_different_architectures_are_not_mixed(tmp_path):
    """The data of each architecture is analysed on its own (CB-023)."""
    x86 = write(tmp_path / "x86", [1000])
    arm = write(tmp_path / "arm", [1000], environment={**ENVIRONMENT, "architecture": "aarch64"})

    with pytest.raises(stats.MixedRunsError, match="architecture"):
        stats.load_runs([x86, arm])
