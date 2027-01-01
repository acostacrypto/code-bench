"""The supply chain checks of the CI cover the whole repository (AC-6.1)."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))


def test_actions_are_pinned_by_commit():
    actions = [line.split("uses:", 1)[1].split("#")[0].strip()
               for workflow in WORKFLOWS for line in workflow.read_text().splitlines()
               if "uses:" in line]

    assert actions
    assert all(re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", action) for action in actions)


@pytest.mark.parametrize("requirements", sorted(ROOT.glob("requirements*.txt")),
                         ids=lambda path: path.name)
def test_every_package_is_pinned_with_a_hash(requirements):
    text = requirements.read_text().replace("\\\n", " ")
    packages = [line for line in text.splitlines() if line and not line.startswith("#")]

    assert packages
    assert all(re.fullmatch(r"[\w.-]+==[\w.]+(\s+--hash=sha256:[0-9a-f]{64})+", line)
               for line in packages)


def test_bandit_reads_every_directory_with_python_code():
    directories = {path.relative_to(ROOT).parts[0] for path in ROOT.rglob("*.py")}
    directories = {name for name in directories
                   if not name.startswith(".") and not (ROOT / name / "pyvenv.cfg").exists()}
    [command] = [line for workflow in WORKFLOWS for line in workflow.read_text().splitlines()
                 if "bin/bandit" in line]

    assert directories <= set(command.split())
