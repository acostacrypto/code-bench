"""The command as users run it."""
import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).parents[2] / "src"


def codebench(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "codebench", *arguments],
        capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(SRC)},
    )


def test_list_output_is_only_the_table():
    result = codebench("list")

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0].split()[:2] == ["variant", "family"]
    assert len(result.stdout.splitlines()) == 20


def test_run_then_summary(tmp_path):
    out = str(tmp_path / "run")

    ran = codebench("run", "--families", "mlkem", "--iterations", "2", "--warmup", "0",
                    "--out", out)
    summary = codebench("summary", out)

    assert (ran.returncode, summary.returncode) == (0, 0), ran.stderr + summary.stderr
    assert "ML-KEM-1024" in summary.stdout
