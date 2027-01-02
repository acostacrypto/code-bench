"""Quantify what Python adds to liboqs, by comparing with its own benchmark, speed_kem.

Both repeat one operation for a given time and average it: speed_kem in C, and
here through liboqs-python, on the same library and machine.
"""
import argparse
import csv
import json
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

from codebench import bench, env, kem, registry

COLUMNS = ("family", "variant", "operation", "c_mean_us", "python_mean_us", "overhead_us",
           "overhead_pct", "overhead_pct_min", "overhead_pct_max")


def parse_speed_kem(text: str) -> dict[tuple[str, str], float]:
    """Mean time in microseconds of each (algorithm, operation) in the output of speed_kem."""
    means, algorithm = {}, None
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) < 4:
            continue
        if cells[0] in bench.OPERATIONS and algorithm:
            means[algorithm, cells[0]] = float(cells[3])
        elif not cells[1]:
            algorithm = cells[0]
    return means


def c_means(speed_kem: str, name: str, duration: int) -> dict[str, float]:
    done = subprocess.run([speed_kem, "--duration", str(duration), name],
                          capture_output=True, text=True, check=True)
    means = parse_speed_kem(done.stdout)
    try:
        return {operation: means[name, operation] for operation in bench.OPERATIONS}
    except KeyError:
        raise ValueError(f"speed_kem gave no times for {name}") from None


def python_means(oqs, name: str, duration: float, clock=time.perf_counter_ns) -> dict[str, float]:
    """The loop of speed_kem: one key pair for all encapsulations, one ciphertext to decapsulate."""

    def mean_us(call) -> float:
        total = count = 0
        end = clock() + duration * 1e9
        while True:
            start = clock()
            call()
            now = clock()
            total, count = total + now - start, count + 1
            if now >= end:
                return total / count / 1000

    with oqs.KeyEncapsulation(name) as instance:
        keygen = mean_us(instance.generate_keypair)
        public_key = instance.generate_keypair()
        encaps = mean_us(lambda: instance.encap_secret(public_key))
        ciphertext, _ = instance.encap_secret(public_key)
        decaps = mean_us(lambda: instance.decap_secret(ciphertext))
    return {"keygen": keygen, "encaps": encaps, "decaps": decaps}


def _measure_both(oqs, name: str, args, python_first: bool) -> dict[str, dict[str, float]]:
    """Measure in C and in Python. The order alternates, so neither always goes first."""
    measures = {
        "c": lambda: c_means(args.speed_kem, name, args.duration),
        "python": lambda: python_means(oqs, name, args.duration),
    }
    order = reversed(measures) if python_first else measures
    return {language: measures[language]() for language in order}


def summarize(samples: list[dict]) -> list[dict]:
    """One row per variant and operation: medians over the rounds of paired values."""
    groups: dict[tuple[str, str, str], list[tuple[float, float]]] = {}
    for sample in samples:
        key = sample["family"], sample["variant"], sample["operation"]
        groups.setdefault(key, []).append((sample["c_mean_us"], sample["python_mean_us"]))

    rows = []
    for (family, variant, operation), pairs in groups.items():
        percent = [100 * (python - c) / c for c, python in pairs]
        rows.append({
            "family": family,
            "variant": variant,
            "operation": operation,
            "c_mean_us": statistics.median(c for c, _ in pairs),
            "python_mean_us": statistics.median(python for _, python in pairs),
            "overhead_us": statistics.median(python - c for c, python in pairs),
            "overhead_pct": statistics.median(percent),
            "overhead_pct_min": min(percent),
            "overhead_pct_max": max(percent),
        })
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="overhead.py", description=__doc__.splitlines()[0])
    parser.add_argument("--variant", action="append", choices=[v.name for v in registry.VARIANTS],
                        help="repeat for several (default: all)")
    parser.add_argument("--duration", type=int, default=3,
                        help="seconds per operation (default: %(default)s)")
    parser.add_argument("--rounds", type=int, default=3,
                        help="times that everything is measured (default: %(default)s)")
    parser.add_argument("--speed-kem", default="speed_kem", help="default: %(default)s")
    parser.add_argument("--out", type=Path, required=True,
                        help="new directory for overhead.csv and overhead.json")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:  # argparse exits by itself on --help and bad usage
        return stop.code
    if args.duration < 1 or args.rounds < 1:
        print("overhead: --duration and --rounds must be at least 1", file=sys.stderr)
        return 2
    if not shutil.which(args.speed_kem):
        print("overhead: speed_kem not found; build the image with --target speed", file=sys.stderr)
        return 2

    try:
        oqs = kem.load_oqs()
        variants = registry.select(registry.FAMILIES, oqs)
        if args.variant:
            variants = [v for v in variants if v.name in args.variant]
        args.out.mkdir(parents=True)
        samples = []
        for round_ in range(1, args.rounds + 1):
            for variant in variants:
                print(f"round {round_}/{args.rounds}: {variant.name}", file=sys.stderr, flush=True)
                means = _measure_both(oqs, variant.name, args, python_first=not round_ % 2)
                samples += [
                    {"round": round_, "family": variant.family, "variant": variant.name,
                     "operation": operation, "c_mean_us": means["c"][operation],
                     "python_mean_us": means["python"][operation]}
                    for operation in bench.OPERATIONS
                ]
        rows = summarize(samples)
        with open(args.out / "overhead.csv", "w", newline="") as handle:
            writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(
                {key: round(value, 3) if isinstance(value, float) else value
                 for key, value in row.items()}
                for row in rows
            )
        report = {"environment": env.collect(oqs), "duration_s": args.duration,
                  "rounds": args.rounds, "samples": samples}
        (args.out / "overhead.json").write_text(json.dumps(report, indent=2) + "\n")
    except (kem.LiboqsError, registry.MissingKemError, ValueError, OSError,
            subprocess.CalledProcessError) as error:
        print(f"overhead: {error}", file=sys.stderr)
        return 2

    for row in rows:
        print(f"{row['variant']:<28}{row['operation']:<8}C {row['c_mean_us']:>12.1f} us  "
              f"Python {row['python_mean_us']:>12.1f} us  {row['overhead_pct']:>+8.1f} %")
    return 0


if __name__ == "__main__":
    sys.exit(main())
