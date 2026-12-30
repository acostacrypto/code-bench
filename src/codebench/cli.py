"""Command line interface.

Exit codes: 0 success, 1 round-trip failure, 2 invalid usage or environment.
"""
import argparse
import statistics
import sys
from dataclasses import asdict
from pathlib import Path

from codebench import bench, env, kem, registry, results

OK, FAILED, USAGE = 0, 1, 2
_ROW = "{:<28}{:<10}{:>6}{:>12}{:>12}{:>12}"
_SUMMARY_ROW = "{:<28}{:<8}{:>6}{:>14}{:>14}{:>10}"


def _families(value: str) -> list[str]:
    return [name for name in value.split(",") if name]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codebench",
        description="Benchmark code-based post-quantum KEMs.",
        epilog="Exit codes: 0 success, 1 round-trip failure, 2 invalid usage or environment.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    families = f"comma-separated, from: {', '.join(registry.FAMILIES)} (default: all)"

    listing = commands.add_parser("list", help="list the variants and their sizes in bytes")
    run = commands.add_parser("run", help="measure keygen, encaps and decaps")
    for command in (listing, run):
        command.add_argument("--families", type=_families, default=list(registry.FAMILIES),
                             help=families)

    defaults = bench.Config()
    run.add_argument("--iterations", type=int, default=defaults.iterations,
                     help="measured repetitions per variant (default: %(default)s)")
    run.add_argument("--warmup", type=int, default=defaults.warmup,
                     help="discarded repetitions (default: %(default)s)")
    run.add_argument("--seed", type=int, default=defaults.seed,
                     help="fixes the order of the variants, not the keys (default: %(default)s)")
    run.add_argument("--conditions", help="free text about the session, stored in run.json")
    run.add_argument("--out", type=Path, required=True,
                     help="new directory for samples.csv and run.json")

    summary = commands.add_parser("summary", help="median and IQR of a finished run")
    summary.add_argument("directory", type=Path, help="directory written by 'run'")
    return parser


def _list(args) -> int:
    variants = registry.select(args.families, kem.load_oqs())
    print(_ROW.format("variant", "family", "level", "public_key", "secret_key", "ciphertext"))
    for v in variants:
        print(_ROW.format(v.name, v.family, v.level, v.public_key, v.secret_key, v.ciphertext))
    return OK


def _run(args) -> int:
    config = bench.Config(args.iterations, args.warmup, args.seed)
    oqs = kem.load_oqs()
    variants = registry.select(args.families, oqs)
    if not variants:
        raise ValueError("no families selected")
    parameters = {
        **asdict(config),
        "families": args.families,
        "variants": [v.name for v in variants],
    }
    failed = set()

    def watched():
        for sample in bench.run(oqs, variants, config):
            if not sample.ok:
                failed.add(sample.variant)
            yield sample

    print(f"Measuring {len(variants)} variants, {config.iterations} iterations each...",
          file=sys.stderr)
    results.write_run(args.out, watched(), parameters, env.collect(oqs), args.conditions)
    print(f"Run written to {args.out}", file=sys.stderr)
    if failed:
        print(f"Round-trip failed for: {', '.join(sorted(failed))}", file=sys.stderr)
        return FAILED
    return OK


def _summary(args) -> int:
    metadata, samples = results.read_run(args.directory)
    groups: dict[tuple[str, str], list] = {}
    for sample in samples:
        groups.setdefault((sample.variant, sample.operation), []).append(sample)

    order = [v.name for v in registry.VARIANTS]
    print(f"run {metadata['run_id']} (times in microseconds)")
    print(_SUMMARY_ROW.format("variant", "op", "n", "median", "iqr", "failures"))
    failures = 0
    for variant, operation in sorted(
        groups, key=lambda k: (order.index(k[0]), bench.OPERATIONS.index(k[1]))
    ):
        group = groups[variant, operation]
        times = [s.elapsed_ns / 1000 for s in group]
        low, _, high = (
            statistics.quantiles(times, n=4, method="inclusive") if len(times) > 1 else times * 3
        )
        failed = sum(not s.ok for s in group)
        failures += failed
        print(_SUMMARY_ROW.format(variant, operation, len(group),
                                  f"{statistics.median(times):.1f}", f"{high - low:.1f}", failed))
    return FAILED if failures else OK


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:  # argparse exits by itself on --help and bad usage
        return stop.code
    command = {"list": _list, "run": _run, "summary": _summary}[args.command]
    try:
        return command(args)
    except (kem.LiboqsError, registry.MissingKemError, ValueError, OSError) as error:
        print(f"codebench: {error}", file=sys.stderr)
        return USAGE
