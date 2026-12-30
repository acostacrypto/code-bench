"""Tests for the algorithm registry (FR-01)."""
import runpy
from pathlib import Path

import pytest

from codebench import kem, registry

CHECK_KEMS = Path(__file__).parents[2] / "docker" / "check-kems.py"


class FakeOqs:
    def __init__(self, enabled):
        self.enabled = enabled

    def get_enabled_kem_mechanisms(self):
        return tuple(self.enabled)


def all_names():
    return [variant.name for variant in registry.VARIANTS]


def test_families():
    assert registry.FAMILIES == ("hqc", "bike", "mceliece", "mlkem")


def test_same_variants_as_the_image_check():
    assert sorted(all_names()) == sorted(runpy.run_path(str(CHECK_KEMS))["EXPECTED"])


def test_select_keeps_only_the_requested_families():
    selected = registry.select(["bike", "mlkem"], FakeOqs(all_names()))
    assert [v.name for v in selected] == [
        "BIKE-L1", "BIKE-L3", "BIKE-L5", "ML-KEM-512", "ML-KEM-768", "ML-KEM-1024",
    ]


def test_unknown_family():
    with pytest.raises(registry.UnknownFamilyError, match="frodo"):
        registry.select(["frodo"], FakeOqs(all_names()))


def test_missing_kem_is_an_error_that_names_the_build_option():
    enabled = [n for n in all_names() if not n.startswith("Classic-McEliece")]
    with pytest.raises(registry.MissingKemError, match="OQS_ENABLE_KEM_CLASSIC_MCELIECE=ON"):
        registry.select(["hqc", "mceliece"], FakeOqs(enabled))


def test_missing_kem_outside_the_selection_is_ignored():
    enabled = [n for n in all_names() if not n.startswith("Classic-McEliece")]
    assert len(registry.select(["hqc"], FakeOqs(enabled))) == 3


@pytest.mark.parametrize("variant", registry.VARIANTS, ids=lambda v: v.name)
def test_level_and_sizes_match_liboqs(variant):
    with kem.load_oqs().KeyEncapsulation(variant.name) as instance:
        details = instance.details
    assert (
        details["claimed_nist_level"],
        details["length_public_key"],
        details["length_secret_key"],
        details["length_ciphertext"],
        details["length_shared_secret"],
    ) == (variant.level, variant.public_key, variant.secret_key, variant.ciphertext, 32)
