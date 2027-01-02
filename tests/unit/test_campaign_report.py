"""Every figure in the tables of a campaign report comes from its summary.csv (AC-4.3)."""
import csv
from pathlib import Path

import pytest

from codebench import bench, registry

CAMPAIGNS = Path(__file__).parents[2] / "docs" / "campaigns"
VARIANTS = {v.name: v for v in registry.VARIANTS}
MCELIECE = ("348864", "460896", "6688128", "6960119", "8192128")
# Fastest key generation of each family and level, and its ML-KEM baseline.
COMPARED = [
    (("HQC-1", "BIKE-L1", "Classic-McEliece-348864f"), "ML-KEM-512"),
    (("HQC-3", "BIKE-L3", "Classic-McEliece-460896f"), "ML-KEM-768"),
    (("HQC-5", "BIKE-L5", "Classic-McEliece-6960119f"), "ML-KEM-1024"),
]


@pytest.fixture(scope="module", params=["v0.1.0", "arm64-2027-01-02"])
def campaign(request):
    return CAMPAIGNS / request.param


@pytest.fixture(scope="module")
def summary(campaign):
    with open(campaign / "summary.csv", newline="") as handle:
        return {(r["variant"], r["operation"]): r for r in csv.DictReader(handle)}


def table(campaign, heading):
    """Rows of the first table under a heading, without its header."""
    text = (campaign / "README.md").read_text().split(f"## {heading}\n", 1)[1]
    lines = text[text.index("|"):].split("\n\n", 1)[0].splitlines()
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]


def value(summary, variant, operation, field="median_us"):
    return float(summary[variant, operation][field])


def test_summary_covers_every_variant_and_operation_without_failures(summary):
    assert set(summary) == {(v, op) for v in VARIANTS for op in bench.OPERATIONS}
    assert {(r["n"], r["failures"]) for r in summary.values()} == {("600", "0")}


def test_sizes():
    """Sizes do not depend on the architecture: only the first campaign lists them."""
    assert table(CAMPAIGNS / "v0.1.0", "Sizes") == [
        [v.name, str(v.level), f"{v.public_key:,}", f"{v.secret_key:,}", f"{v.ciphertext:,}",
         f"{v.public_key + v.ciphertext:,}"]
        for v in registry.VARIANTS if not v.name.endswith("f")
    ]


def test_times(campaign, summary):
    def cell(variant, operation):
        median, low, high = (value(summary, variant, operation, field)
                             for field in ("median_us", "q1_us", "q3_us"))
        return f"{median:,.1f} ({low:,.1f}–{high:,.1f})"

    assert table(campaign, "Times") == [
        [name, *(cell(name, op) for op in bench.OPERATIONS)] for name in VARIANTS
    ]


def test_ratios_to_the_baseline(campaign, summary):
    expected = []
    for names, baseline in COMPARED:
        for name in names:
            assert VARIANTS[name].level == VARIANTS[baseline].level
            ratios = [value(summary, name, op) / value(summary, baseline, op)
                      for op in bench.OPERATIONS]
            expected.append([str(VARIANTS[name].level), name, *(f"{r:,.1f}" for r in ratios)])

    assert table(campaign, "Relative to ML-KEM") == expected


def test_mceliece_pairs(campaign, summary):
    expected = []
    for params in MCELIECE:
        base, fast = f"Classic-McEliece-{params}", f"Classic-McEliece-{params}f"
        first = value(summary, base, "keygen", "q1_us") / value(summary, fast, "keygen") - 1
        medians = [value(summary, base, op) / value(summary, fast, op) - 1
                   for op in bench.OPERATIONS]
        expected.append([params, *(f"{100 * change:+z.1f} %" for change in (first, *medians))])

    assert table(campaign, "Classic McEliece with and without `f`") == expected


def test_variation_between_sessions(campaign, summary):
    expected = []
    for family in registry.FAMILIES:
        names = [v.name for v in registry.VARIANTS if v.family == family]
        largest = [max(value(summary, n, op, "session_spread_pct") for n in names)
                   for op in bench.OPERATIONS]
        expected.append([family, *(f"{spread:.1f} %" for spread in largest)])

    assert table(campaign, "Variation between sessions") == expected


def test_the_table_of_the_main_readme():
    """The headline figures come from the first campaign and the registry too."""
    with open(CAMPAIGNS / "v0.1.0" / "summary.csv", newline="") as handle:
        medians = {(r["variant"], r["operation"]): float(r["median_us"])
                   for r in csv.DictReader(handle)}
    expected = []
    for name in ("HQC-1", "BIKE-L1", "Classic-McEliece-348864f", "ML-KEM-512"):
        v = VARIANTS[name]
        expected.append([name, f"{v.public_key:,}", f"{v.ciphertext:,}",
                         *(f"{medians[name, op]:,.1f}" for op in bench.OPERATIONS)])

    assert table(CAMPAIGNS.parents[1], "What the measurements show") == expected
