"""The notebook runs from start to end without intervention (AC-4.2)."""
import os
import subprocess
from pathlib import Path

from codebench import bench, env, kem, registry, results

ROOT = Path(__file__).parents[2]


def test_notebook_creates_table_and_figures(tmp_path):
    oqs = kem.load_oqs()
    config = bench.Config(iterations=2, warmup=0)
    variants = registry.select(registry.FAMILIES[2:], oqs)  # McEliece and ML-KEM
    results.write_run(tmp_path / "run", bench.run(oqs, variants, config),
                      {"iterations": 2}, env.collect(oqs))

    done = subprocess.run(
        ["jupyter", "execute", str(ROOT / "analysis" / "analysis.ipynb"),
         f"--output={tmp_path / 'report.ipynb'}"],
        capture_output=True, text=True,
        env={**os.environ, "HOME": str(tmp_path), "CODEBENCH_RUNS": str(tmp_path / "run"),
             "CODEBENCH_OUT": str(tmp_path / "out")},
    )

    assert done.returncode == 0, done.stderr
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == [
        "keygen_mceliece.png", "sizes.png", "summary.csv", "times.png"]
    assert (tmp_path / "report.ipynb").is_file()


def test_command_accepts_paths_relative_to_where_it_is_run(tmp_path):
    oqs = kem.load_oqs()
    variants = registry.select(["mlkem"], oqs)
    config = bench.Config(iterations=2, warmup=0)
    results.write_run(tmp_path / "run", bench.run(oqs, variants, config),
                      {"iterations": 2}, env.collect(oqs))

    done = subprocess.run(
        ["sh", str(ROOT / "docker" / "codebench-analyze"), "run"],
        cwd=tmp_path, capture_output=True, text=True,
        env={**os.environ, "CODEBENCH_OUT": "out",
             "CODEBENCH_NOTEBOOK": str(ROOT / "analysis" / "analysis.ipynb")},
    )

    assert done.returncode == 0, done.stderr[-2000:]
    assert (tmp_path / "out" / "summary.csv").is_file()
    assert (tmp_path / "out" / "report.ipynb").is_file()
