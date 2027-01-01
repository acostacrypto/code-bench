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


def test_tool_images_are_pinned_by_digest():
    images = [line.split(":", 1)[1].strip() for workflow in WORKFLOWS
              for line in workflow.read_text().splitlines()
              if re.match(r"\s+(SYFT|TRIVY)_IMAGE:", line)]

    assert len(images) == 2
    assert all(re.fullmatch(r"[\w./-]+:[\w.]+@sha256:[0-9a-f]{64}", image) for image in images)


def test_the_build_job_publishes_the_sbom_and_scans_the_image():
    text = "".join(workflow.read_text() for workflow in WORKFLOWS)
    build_job = text.split("\n  build-and-test:\n", 1)[1].split("\n  security:\n", 1)[0]

    assert "actions/upload-artifact@" in build_job
    assert '.name == "liboqs"' in build_job
    assert "--severity HIGH,CRITICAL --exit-code 1" in build_job
