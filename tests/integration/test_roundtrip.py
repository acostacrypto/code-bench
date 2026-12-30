"""Key generation, encapsulation and decapsulation of every variant (FR-02)."""
from dataclasses import fields

import pytest

from codebench import kem, registry


@pytest.fixture(scope="module")
def oqs():
    return kem.load_oqs()


@pytest.mark.parametrize("variant", registry.VARIANTS, ids=lambda v: v.name)
def test_round_trip_matches_the_registry(oqs, variant):
    result = kem.round_trip(oqs, variant.name)

    assert result.ok
    assert (result.public_key, result.secret_key, result.ciphertext) == (
        variant.public_key, variant.secret_key, variant.ciphertext,
    )
    assert result.shared_secret == 32


@pytest.mark.parametrize("variant", registry.VARIANTS, ids=lambda v: v.name)
def test_tampered_ciphertext_does_not_give_the_same_secret(oqs, variant):
    def flip_first_bit(ciphertext):
        return bytes([ciphertext[0] ^ 1]) + ciphertext[1:]

    try:
        result = kem.round_trip(oqs, variant.name, tamper=flip_first_bit)
    except RuntimeError:
        return  # rejecting the ciphertext is also correct
    assert not result.ok


def test_result_holds_no_key_material(oqs):
    result = kem.round_trip(oqs, "ML-KEM-512")

    assert {type(getattr(result, f.name)) for f in fields(result)} == {bool, int}
