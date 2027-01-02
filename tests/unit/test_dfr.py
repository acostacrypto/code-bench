"""Failure counts are reported as upper bounds, never as a zero rate (CB-022)."""
import json
import math
import random

import pytest

import dfr
from educational import dfr as toy


class _Kem:
    """Stands in for oqs: the secrets differ in every `every`-th round-trip."""

    def __init__(self, every):
        self.every, self.calls = every, 0

    def KeyEncapsulation(self, name):
        oqs = self

        class Instance:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def generate_keypair(self):
                return b"public"

            def export_secret_key(self):
                return b"secret"

            def encap_secret(self, public_key):
                return b"ciphertext", b"shared"

            def decap_secret(self, ciphertext):
                oqs.calls += 1
                return b"other" if oqs.calls % oqs.every == 0 else b"shared"

        return Instance()


def test_every_mismatch_is_counted():
    assert dfr.count_failures(_Kem(every=4), "BIKE-L1", 20) == 5


@pytest.mark.parametrize("trials", [1, 10, 1000, 10**7])
def test_without_failures_the_bound_is_about_three_over_n(trials):
    bound = dfr.upper_bound(0, trials)

    assert bound == pytest.approx(1 - 0.05 ** (1 / trials), rel=1e-6)
    assert bound > 0
    assert toy.upper_bound(0, trials) == pytest.approx(bound, rel=1e-6)
    if trials >= 1000:
        assert bound == pytest.approx(3 / trials, rel=0.01)


@pytest.mark.parametrize(("failures", "trials"), [(1, 10), (3, 50), (20, 400)])
def test_the_bound_leaves_five_percent_below_the_observed_count(failures, trials):
    p = dfr.upper_bound(failures, trials)
    tail = sum(math.comb(trials, i) * p**i * (1 - p) ** (trials - i) for i in range(failures + 1))

    assert tail == pytest.approx(0.05, rel=1e-6)
    assert p > failures / trials


def test_all_failures_bound_nothing():
    assert dfr.upper_bound(7, 7) == 1.0


@pytest.mark.parametrize(("failures", "trials"), [(0, 0), (-1, 5), (6, 5)])
def test_impossible_counts_are_rejected(failures, trials):
    with pytest.raises(ValueError):
        dfr.upper_bound(failures, trials)


@pytest.mark.parametrize("parts", [1, 3, 4])
def test_the_trials_are_shared_without_losing_any(parts):
    assert sum(dfr._split(10, parts)) == 10


def test_real_round_trips_succeed_and_tampered_ones_are_counted():
    oqs = dfr.kem.load_oqs()
    flip = lambda ciphertext: bytes([ciphertext[0] ^ 1]) + ciphertext[1:]  # noqa: E731

    assert dfr.count_failures(oqs, "BIKE-L1", 5) == 0
    assert dfr.count_failures(oqs, "BIKE-L1", 5, tamper=flip) == 5


def test_the_command_writes_bounds_and_the_environment(tmp_path, capsys):
    out = tmp_path / "dfr.json"

    assert dfr.main(["--variant", "BIKE-L1", "--trials", "6", "--workers", "2",
                     "--out", str(out)]) == 0

    report = json.loads(out.read_text())
    [result] = report["results"]
    assert (result["trials"], result["failures"]) == (6, 0)
    assert result["dfr_upper_bound"] == pytest.approx(1 - 0.05 ** (1 / 6))
    assert report["environment"]["architecture"]
    assert "DFR <= 3.93e-01" in capsys.readouterr().out
    assert dfr.main(["--trials", "1", "--out", str(out)]) == 2  # never overwrites


@pytest.mark.parametrize("arguments", [["--trials", "0"], ["--workers", "0"], ["--variant", "x"]])
def test_the_command_rejects_bad_usage(arguments):
    assert dfr.main(arguments) == 2


def test_the_toy_module_never_fails_with_t_errors_and_does_with_one_more():
    rng = random.Random(1)

    assert toy.count_failures(4, 2, 2, 200, rng) == 0
    assert toy.count_failures(4, 2, 3, 200, rng) > 100


def test_the_toy_command_reports_a_bound(capsys):
    assert toy.main(["--trials", "100"]) == 0

    output = capsys.readouterr().out
    assert output.startswith(toy.WARNING)
    assert "0 failures in 100 trials; DFR <= 2.95e-02" in output
