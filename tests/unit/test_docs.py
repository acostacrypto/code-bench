"""The documentation must not drift from the code."""
import re
import shlex
import tomllib
from pathlib import Path

import pytest

from codebench import cli

ROOT = Path(__file__).parents[2]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _codebench_commands() -> list[list[str]]:
    commands = []
    for block in re.findall(r"^```bash\n(.*?)^```", README, re.MULTILINE | re.DOTALL):
        for line in block.replace("\\\n", " ").splitlines():
            words = shlex.split(line.replace("$i", "1"))
            if "codebench" in words:
                commands.append(words[words.index("codebench") + 1:])
    return commands


def test_readme_codebench_commands_are_accepted_by_the_cli():
    commands = _codebench_commands()
    assert {words[0] for words in commands} == {"list", "run", "summary"}
    for words in commands:
        cli._parser().parse_args(words)  # exits on an unknown option or a bad value


@pytest.mark.parametrize("document", ["README.md", "SECURITY.md", "educational/README.md"])
def test_relative_links_exist(document):
    path = ROOT / document
    for target in re.findall(r"\]\(([^)#]+)", path.read_text(encoding="utf-8")):
        if "://" not in target:
            assert (path.parent / target).exists(), target


def test_citation_matches_the_project():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert f"\nversion: {project['version']}\n" in citation
    assert f"\nlicense: {project['license']}\n" in citation
