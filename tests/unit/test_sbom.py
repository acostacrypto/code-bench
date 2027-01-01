"""The SBOM entry of liboqs, which scanners cannot detect, matches the build (AC-6.1)."""
import json
import re
from pathlib import Path

from codebench import kem

ROOT = Path(__file__).parents[2]


def test_entry_describes_the_liboqs_that_the_image_builds():
    dockerfile = (ROOT / "Dockerfile").read_text()
    [commit] = set(re.findall(r"^ARG LIBOQS_REF=([0-9a-f]{40})$", dockerfile, re.M))
    document = json.loads((ROOT / "docker" / "liboqs.cdx.json").read_text())

    [library] = document["components"]
    assert (document["bomFormat"], library["name"]) == ("CycloneDX", "liboqs")
    assert library["version"] == kem.LIBOQS_VERSION
    assert library["purl"] == f"pkg:github/open-quantum-safe/liboqs@{commit}"
    assert f":liboqs:{kem.LIBOQS_VERSION}:" in library["cpe"]


def test_image_carries_the_entry():
    assert "\nCOPY docker/liboqs.cdx.json /opt/oqs/" in (ROOT / "Dockerfile").read_text()
