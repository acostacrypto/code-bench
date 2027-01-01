"""The benchmark and the educational module do not depend on each other (AC-5.3)."""
import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]


def imported(directory):
    """Top-level names imported anywhere in the sources, including inside functions."""
    names = set()
    sources = sorted(directory.rglob("*.py"))
    assert sources
    for source in sources:
        for node in ast.walk(ast.parse(source.read_text())):
            if isinstance(node, ast.Import):
                names |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names.add(node.module.split(".")[0])
    return names


@pytest.mark.parametrize(("directory", "forbidden"), [
    ("src/codebench", {"educational"}),
    ("analysis", {"educational"}),
    ("educational", {"codebench", "oqs"}),
])
def test_sources_do_not_import(directory, forbidden):
    assert not imported(ROOT / directory) & forbidden


def test_importing_the_benchmark_does_not_load_the_educational_module():
    program = (
        "import importlib, pkgutil, sys, codebench\n"
        "for module in pkgutil.iter_modules(codebench.__path__):\n"
        "    if module.name != '__main__':\n"
        "        importlib.import_module('codebench.' + module.name)\n"
        "print(sorted(name for name in sys.modules if name.split('.')[0] == 'educational'))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", program], cwd=ROOT, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{ROOT}",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )

    assert done.returncode == 0, done.stderr
    assert done.stdout == "[]\n"
