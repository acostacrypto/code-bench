"""Measurement engine (FR-03): warm-up, repetitions, order and timing."""
import itertools

import pytest

from codebench import bench, registry


class FakeKem:
    """Records every call and advances a fake clock by a fixed cost per operation."""

    COSTS = {"keygen": 100, "encaps": 20, "decaps": 3}

    def __init__(self, oqs, name):
        self.oqs, self.name = oqs, name

    def __enter__(self):
        self.oqs.now += 1_000_000  # setup must not be timed
        return self

    def __exit__(self, *exc):
        self.oqs.now += 1_000_000

    def _run(self, operation):
        self.oqs.calls.append((self.name, operation))
        self.oqs.now += self.COSTS[operation]

    def generate_keypair(self):
        self._run("keygen")
        return b"pk"

    def encap_secret(self, public_key):
        self._run("encaps")
        return b"ct", b"secret"

    def decap_secret(self, ciphertext):
        self._run("decaps")
        return b"wrong" if self.name in self.oqs.broken else b"secret"


class FakeOqs:
    def __init__(self, broken=()):
        self.now, self.calls, self.broken = 0, [], set(broken)

    def KeyEncapsulation(self, name):
        return FakeKem(self, name)

    def clock(self):
        return self.now


VARIANTS = tuple(v for v in registry.VARIANTS if v.family in ("hqc", "bike"))


def measure(oqs=None, **config):
    oqs = oqs or FakeOqs()
    config = bench.Config(**{"iterations": 3, "warmup": 2, "seed": 1, **config})
    return oqs, list(bench.run(oqs, VARIANTS, config, clock=oqs.clock))


def variant_order(oqs):
    return [name for name, operation in oqs.calls if operation == "keygen"]


def test_one_sample_per_variant_operation_and_iteration():
    _, samples = measure()

    assert sorted((s.variant, s.operation, s.iteration) for s in samples) == sorted(
        itertools.product([v.name for v in VARIANTS], bench.OPERATIONS, range(3))
    )


def test_warmup_runs_but_is_not_reported():
    oqs, samples = measure()

    assert len(oqs.calls) == (2 + 3) * len(VARIANTS) * len(bench.OPERATIONS)
    assert len(samples) == 3 * len(VARIANTS) * len(bench.OPERATIONS)


def test_only_the_operation_is_timed():
    _, samples = measure()

    assert {(s.operation, s.elapsed_ns) for s in samples} == set(FakeKem.COSTS.items())


def test_each_block_runs_every_variant_once_in_shuffled_order():
    oqs, _ = measure(iterations=20, warmup=0)
    order = variant_order(oqs)
    blocks = [tuple(order[i:i + len(VARIANTS)]) for i in range(0, len(order), len(VARIANTS))]

    assert all(sorted(block) == sorted(v.name for v in VARIANTS) for block in blocks)
    assert len(set(blocks)) > 1


def test_same_seed_gives_same_order():
    first, _ = measure(seed=7)
    again, _ = measure(seed=7)
    other, _ = measure(seed=8)

    assert variant_order(first) == variant_order(again)
    assert variant_order(first) != variant_order(other)


def test_failed_round_trip_is_marked():
    _, samples = measure(FakeOqs(broken={"BIKE-L1"}))

    assert {s.variant for s in samples if not s.ok} == {"BIKE-L1"}


def test_family_is_recorded():
    _, samples = measure()

    assert {(s.variant, s.family) for s in samples} == {(v.name, v.family) for v in VARIANTS}


@pytest.mark.parametrize("config", [{"iterations": 0}, {"warmup": -1}])
def test_invalid_config(config):
    with pytest.raises(ValueError):
        bench.Config(**config)
