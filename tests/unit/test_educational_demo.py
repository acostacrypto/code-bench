"""The demonstration of the educational module warns on every run (FR-06, AC-5.2)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from educational import demo

ROOT = Path(__file__).parents[2]
WARNING = "PARÁMETROS INSEGUROS — SOLO DIDÁCTICO"


def run(capsys, *argv):
    code = demo.main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def labelled(out):
    """The "name: value" lines of the output."""
    return dict(line.split(": ", 1) for line in out.splitlines() if ": " in line)


def xor(a, b):
    return "".join(str(int(x) ^ int(y)) for x, y in zip(a, b, strict=True))


@pytest.mark.parametrize(("argv", "code"), [
    ([], 0),
    (["--m", "5", "--t", "3", "--seed", "9"], 0),
    (["--help"], 0),
    (["--m", "9"], 2),
    (["--m", "4", "--t", "4"], 2),
    (["--m", "four"], 2),
    (["--unknown"], 2),
])
def test_every_run_starts_with_the_warning(capsys, argv, code):
    found, out, _ = run(capsys, *argv)

    assert found == code
    assert out.splitlines()[0] == WARNING


@pytest.mark.parametrize("m", ["9", "13"])
def test_large_fields_are_rejected(capsys, m):
    code, _, err = run(capsys, "--m", m, "--t", "2")

    assert code == 2
    assert "m must be between 2 and 8" in err


@pytest.mark.parametrize("argv", [["--m", "4", "--t", "2"], ["--m", "6", "--t", "4"]])
def test_steps_are_consistent(capsys, argv):
    values = labelled(run(capsys, *argv)[1])

    assert values["recovered message"] == values["message"]
    assert values["errors e"].count("1") == int(argv[-1])
    assert xor(values["codeword m·G'"], values["errors e"]) == values["ciphertext c"]
    assert xor(values["codeword m·G'"], values["ciphertext c"]).count("1") == int(argv[-1])


def test_public_matrix_is_shown_only_when_it_fits(capsys):
    small = run(capsys)[1]
    large = run(capsys, "--m", "6", "--t", "4")[1]

    rows = [line.strip() for line in small.splitlines() if line.startswith("  ")]
    assert len(rows) == 8 and {len(row) for row in rows} == {16}
    assert not [line for line in large.splitlines() if line.startswith("  ")]


def test_same_seed_gives_the_same_output(capsys):
    assert run(capsys, "--seed", "5") == run(capsys, "--seed", "5")
    assert run(capsys, "--seed", "5") != run(capsys, "--seed", "6")


def test_runs_as_a_module_in_a_plain_locale():
    done = subprocess.run(
        [sys.executable, "-m", "educational"], cwd=ROOT, capture_output=True, encoding="utf-8",
        env={**os.environ, "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
    )

    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith(WARNING + "\n")
