"""Statistics over the runs of a campaign."""
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from codebench import bench, registry, results


class MixedRunsError(ValueError):
    """The runs were not measured under the same builds, machine and parameters."""


def _identity(metadata: dict) -> dict:
    environment, parameters = metadata["environment"], metadata["parameters"]
    liboqs = environment.get("liboqs", {})
    return {
        "liboqs version": liboqs.get("version"),
        "liboqs commit": liboqs.get("commit"),
        "CPU": environment.get("cpu", {}).get("model"),
        "architecture": environment.get("architecture"),
        "repository commit": environment.get("repository_commit"),
        "iterations": parameters.get("iterations"),
        "variants": parameters.get("variants"),
    }


def load_runs(directories: Sequence[Path]) -> list[tuple[dict, list[bench.Sample]]]:
    """Read the runs, one per session, and check that they can be compared."""
    if not directories:
        raise ValueError("no runs to analyse")
    runs = [results.read_run(directory) for directory in directories]
    first = _identity(runs[0][0])
    for metadata, _ in runs[1:]:
        different = [key for key, value in _identity(metadata).items() if value != first[key]]
        if different:
            raise MixedRunsError(f"runs differ in: {', '.join(different)}")
    return runs


def summarize(runs, resamples: int = 10_000, seed: int = 0) -> list[dict]:
    """One row per variant and operation, with times in microseconds.

    The 95 % interval of the median is a percentile bootstrap that resamples
    within each session. Failed round-trips are counted, not timed.
    """
    groups: dict[tuple[str, str], list[list[float]]] = {}
    failures: dict[tuple[str, str], int] = {}
    for session, (_, samples) in enumerate(runs):
        for sample in samples:
            key = sample.variant, sample.operation
            sessions = groups.setdefault(key, [[] for _ in runs])
            failures.setdefault(key, 0)
            if sample.ok:
                sessions[session].append(sample.elapsed_ns / 1000)
            else:
                failures[key] += 1

    order = {v.name: (i, v.family) for i, v in enumerate(registry.VARIANTS)}
    rng = np.random.default_rng(seed)
    rows = []
    for key in sorted(groups, key=lambda k: (order[k[0]][0], bench.OPERATIONS.index(k[1]))):
        variant, operation = key
        sessions = [np.array(times) for times in groups[key] if times]
        row = {"family": order[variant][1], "variant": variant, "operation": operation,
               "n": sum(len(s) for s in sessions), "failures": failures[key]}
        if sessions:
            pooled = np.concatenate(sessions)
            q1, median, q3 = np.quantile(pooled, [0.25, 0.5, 0.75])
            medians = [float(np.median(s)) for s in sessions]
            replicas = np.concatenate(
                [s[rng.integers(len(s), size=(resamples, len(s)))] for s in sessions], axis=1
            )
            low, high = np.quantile(np.median(replicas, axis=1), [0.025, 0.975])
            row |= {
                "median_us": float(median), "q1_us": float(q1), "q3_us": float(q3),
                "ci_low_us": float(low), "ci_high_us": float(high),
                "session_medians_us": medians,
                "session_spread_pct": float(100 * (max(medians) - min(medians)) / median)
                if median else 0.0,
            }
        rows.append(row)
    return rows
