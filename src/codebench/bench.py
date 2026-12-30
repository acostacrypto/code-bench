"""Time keygen, encaps and decaps with warm-up and interleaved variants."""
import random
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

from codebench.registry import Variant

OPERATIONS = ("keygen", "encaps", "decaps")


@dataclass(frozen=True)
class Config:
    iterations: int = 200
    warmup: int = 10
    seed: int = 1

    def __post_init__(self):
        if self.iterations < 1:
            raise ValueError("iterations must be at least 1")
        if self.warmup < 0:
            raise ValueError("warmup cannot be negative")


@dataclass(frozen=True)
class Sample:
    family: str
    variant: str
    operation: str
    iteration: int
    elapsed_ns: int
    ok: bool


def run(
    oqs,
    variants: Sequence[Variant],
    config: Config,
    clock: Callable[[], int] = time.perf_counter_ns,
) -> Iterator[Sample]:
    """Yield the samples block by block; each block runs every variant once.

    The seed fixes the order of the variants. It does not affect the keys, whose
    randomness comes from liboqs.
    """
    order = random.Random(config.seed)
    for block in range(config.warmup + config.iterations):
        iteration = block - config.warmup  # negative during warm-up
        for variant in order.sample(variants, len(variants)):
            elapsed, ok = _measure(oqs, variant.name, clock)
            if iteration < 0:
                continue
            for operation, nanoseconds in zip(OPERATIONS, elapsed, strict=True):
                yield Sample(variant.family, variant.name, operation, iteration, nanoseconds, ok)


def _measure(oqs, name: str, clock: Callable[[], int]) -> tuple[tuple[int, int, int], bool]:
    """Run one round-trip, timing each operation and nothing else."""
    with oqs.KeyEncapsulation(name) as instance:
        start = clock()
        public_key = instance.generate_keypair()
        keygen = clock() - start

        start = clock()
        ciphertext, sent = instance.encap_secret(public_key)
        encaps = clock() - start

        start = clock()
        received = instance.decap_secret(ciphertext)
        decaps = clock() - start
    return (keygen, encaps, decaps), received == sent
