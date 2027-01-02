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


def _anchors(path: Path) -> set[str]:
    """The anchors that GitHub gives to the headings of a document."""
    text = re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.M | re.S)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
            for title in re.findall(r"^#+ +(.*)$", text, re.M)}


DOCUMENTS = sorted(
    str(path.relative_to(ROOT)) for path in
    [*ROOT.glob("*.md"), *ROOT.glob("educational/*.md"), *ROOT.glob("docs/**/*.md")]
)


@pytest.mark.parametrize("document", DOCUMENTS)
def test_relative_links_and_anchors_exist(document):
    path = ROOT / document
    for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
        if "://" in target:
            continue
        name, _, anchor = target.partition("#")
        linked = path.parent / name if name else path
        assert linked.exists(), target
        if anchor and linked.suffix == ".md":
            assert anchor in _anchors(linked), target


def test_citation_matches_the_project():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert f"\nversion: {project['version']}\n" in citation
    assert f"\nlicense: {project['license']}\n" in citation
