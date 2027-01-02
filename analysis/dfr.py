"""Estimate the decryption failure rate (DFR) of KEMs by running many round-trips.

With no failure in N trials nothing says that the DFR is zero: it is only bounded,
roughly by 3/N with 95 % confidence.
"""
import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from codebench import env, kem, registry

CONFIDENCE = 0.95
_BIKE = ("BIKE-L1", "BIKE-L3", "BIKE-L5")


def upper_bound(failures: int, trials: int, confidence: float = CONFIDENCE) -> float:
    """One-sided Clopper-Pearson bound: the largest rate that still explains the count."""
    if not 0 <= failures <= trials or trials < 1:
        raise ValueError("need 0 <= failures <= trials and at least one trial")
    if failures == trials:
        return 1.0

    def at_most_observed(p: float) -> float:
        term = math.lgamma(trials + 1)
        return sum(
            math.exp(term - math.lgamma(i + 1) - math.lgamma(trials - i + 1)
                     + i * math.log(p) + (trials - i) * math.log1p(-p))
            for i in range(failures + 1)
        )

    low, high = failures / trials, 1.0
    for _ in range(100):
        middle = (low + high) / 2
        if not low < middle < high:
            break
        if at_most_observed(middle) > 1 - confidence:
            low = middle
        else:
            high = middle
    return high


def count_failures(oqs, name: str, trials: int, tamper=None) -> int:
    """Round-trips, each with a new key, whose two shared secrets differ."""
    return sum(not kem.round_trip(oqs, name, tamper).ok for _ in range(trials))


def _worker(job: tuple[str, int]) -> int:
    return count_failures(kem.load_oqs(), *job)


def _split(trials: int, parts: int) -> list[int]:
    return [trials // parts + (i < trials % parts) for i in range(parts)]


def measure(name: str, trials: int, workers: int) -> dict:
    jobs = [(name, size) for size in _split(trials, min(workers, trials))]
    if workers == 1:
        failures = sum(map(_worker, jobs))
    else:
        with ProcessPoolExecutor(workers) as pool:
            failures = sum(pool.map(_worker, jobs))
    return {"variant": name, "trials": trials, "failures": failures,
            "confidence": CONFIDENCE, "dfr_upper_bound": upper_bound(failures, trials)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dfr.py", description=__doc__.splitlines()[0])
    parser.add_argument("--variant", action="append", choices=[v.name for v in registry.VARIANTS],
                        help="repeat for several (default: the three BIKE variants)")
    parser.add_argument("--trials", type=int, default=10_000,
                        help="round-trips per variant (default: %(default)s)")
    parser.add_argument("--workers", type=int, default=os.cpu_count(),
                        help="processes (default: one per CPU)")
    parser.add_argument("--out", type=Path, help="JSON file for the results and the environment")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:  # argparse exits by itself on --help and bad usage
        return stop.code
    if args.trials < 1 or args.workers < 1:
        print("dfr: --trials and --workers must be at least 1", file=sys.stderr)
        return 2
    if args.out and args.out.exists():
        print(f"dfr: {args.out} already exists", file=sys.stderr)
        return 2

    try:
        oqs = kem.load_oqs()
        results = []
        for name in args.variant or _BIKE:
            result = measure(name, args.trials, args.workers)
            results.append(result)
            print(f"{name}: {result['failures']} failures in {args.trials} trials; "
                  f"DFR <= {result['dfr_upper_bound']:.2e} ({CONFIDENCE:.0%} confidence)",
                  flush=True)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            report = {"environment": env.collect(oqs), "results": results}
            args.out.write_text(json.dumps(report, indent=2) + "\n")
    except (kem.LiboqsError, OSError) as error:
        print(f"dfr: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
