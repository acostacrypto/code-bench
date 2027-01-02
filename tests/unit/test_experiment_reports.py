"""The tables of the experiment reports match their data (CB-021, CB-022)."""
import csv
import re
from pathlib import Path

import dfr

DOCS = Path(__file__).parents[2] / "docs"


def rows(report, first_column):
    lines = (DOCS / report / "README.md").read_text().splitlines()
    return [[cell.strip() for cell in line.strip("|").split("|")]
            for line in lines if line.startswith(f"| {first_column}")]


def test_the_overhead_tables_match_the_data():
    with open(DOCS / "speed_kem" / "overhead.csv", newline="") as handle:
        data = {(r["variant"], r["operation"]): r for r in csv.DictReader(handle)}

    table = rows("speed_kem", "Classic-") + rows("speed_kem", "HQC-") + rows(
        "speed_kem", "BIKE-") + rows("speed_kem", "ML-KEM-")
    full = [row for row in table if len(row) == 4]
    encaps = [row for row in table if len(row) == 5]

    assert len(full) == 19 and len(encaps) == 10
    for variant, *cells in full:
        for operation, cell in zip(("keygen", "encaps", "decaps"), cells, strict=True):
            row = data[variant, operation]
            assert cell == (f"{float(row['c_mean_us']):,.1f} "
                            f"({float(row['overhead_pct']):+z.1f} %)")
    for variant, _, c, python, difference in encaps:
        row = data[variant, "encaps"]
        assert (c, python, difference) == (
            f"{float(row['c_mean_us']):,.1f}", f"{float(row['python_mean_us']):,.1f}",
            f"{float(row['overhead_us']):+,.1f}")


def test_the_failure_bounds_match_the_counts():
    table = rows("dfr", "BIKE-") + rows("dfr", "Toy ")

    assert len(table) == 4
    for _, trials, failures, bound in table:
        assert re.fullmatch(r"\d\.\d\de-\d\d", bound)
        assert bound == f"{dfr.upper_bound(int(failures), int(trials.replace(',', ''))):.2e}"
