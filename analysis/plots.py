"""Static figures. Variants are rows, so every mark is identified by its label."""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from codebench import bench, registry

# Fixed slot per family, validated for colour-vision deficiencies on a light surface.
COLORS = {"hqc": "#257de0", "bike": "#f47230", "mceliece": "#00b894", "mlkem": "#f2a600"}
NAMES = {"hqc": "HQC", "bike": "BIKE", "mceliece": "Classic McEliece", "mlkem": "ML-KEM"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"

plt.rcParams.update({
    "font.size": 9, "text.color": TEXT, "axes.labelcolor": MUTED, "axes.edgecolor": GRID,
    "xtick.color": MUTED, "ytick.color": TEXT, "axes.titlesize": 10, "figure.dpi": 150,
})


def _rows(ax, names):
    ax.set_yticks(range(len(names)), names)
    ax.set_ylim(len(names) - 0.5, -0.5)
    ax.set_xscale("log")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.tick_params(length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)


def _legend(figure, families):
    handles = [Line2D([], [], marker="o", linestyle="", color=COLORS[f], label=NAMES[f])
               for f in registry.FAMILIES if f in families]
    figure.legend(handles=handles, loc="outside upper center", ncols=len(handles), frameon=False)


def sizes(variants):
    """Public key, secret key and ciphertext sizes."""
    # "f" variants have the same sizes as their base parameter set.
    shown = [v for v in variants if not v.name.endswith("f")]
    figure, axes = plt.subplots(1, 3, figsize=(10, 0.3 * len(shown) + 1.2), sharey=True,
                                layout="constrained")
    panels = [("public_key", "Public key"), ("secret_key", "Secret key"),
              ("ciphertext", "Ciphertext")]
    for ax, (field, title) in zip(axes, panels, strict=True):
        for row, v in enumerate(shown):
            ax.plot(getattr(v, field), row, "o", color=COLORS[v.family], markersize=7)
        _rows(ax, [v.name for v in shown])
        ax.set_title(title)
        ax.set_xlabel("bytes (log scale)")
    _legend(figure, {v.family for v in shown})
    return figure


def times(rows):
    """Median time of each operation with its 95 % confidence interval."""
    names = list(dict.fromkeys(r["variant"] for r in rows))
    figure, axes = plt.subplots(1, 3, figsize=(10, 0.26 * len(names) + 1.2), sharey=True,
                                sharex=True, layout="constrained")
    for ax, operation in zip(axes, bench.OPERATIONS, strict=True):
        for r in rows:
            if r["operation"] != operation or "median_us" not in r:
                continue
            median = r["median_us"]
            ax.errorbar(median, names.index(r["variant"]),
                        xerr=[[median - r["ci_low_us"]], [r["ci_high_us"] - median]],
                        fmt="o", color=COLORS[r["family"]], markersize=6, capsize=3)
        _rows(ax, names)
        ax.set_title(operation)
        ax.set_xlabel("microseconds (log scale)")
    _legend(figure, {r["family"] for r in rows})
    return figure


def keygen_mceliece(runs):
    """Every McEliece key generation, to show the spread that a median hides."""
    values: dict[str, list[float]] = {}
    for _, samples in runs:
        for s in samples:
            if s.family == "mceliece" and s.operation == "keygen" and s.ok:
                values.setdefault(s.variant, []).append(s.elapsed_ns / 1e6)
    names = [v.name for v in registry.VARIANTS if v.name in values]
    figure, ax = plt.subplots(figsize=(8, 0.34 * len(names) + 1.2), layout="constrained")
    for row, name in enumerate(names):
        points = values[name]
        offsets = [row + ((i * 0.618) % 1 - 0.5) * 0.5 for i in range(len(points))]
        ax.plot(points, offsets, ".", color=COLORS["mceliece"], markersize=4, alpha=0.5)
    if names:
        _rows(ax, names)
    ax.set_title("Classic McEliece key generation, one dot per repetition")
    ax.set_xlabel("milliseconds (log scale)")
    return figure
