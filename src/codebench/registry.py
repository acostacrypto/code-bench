"""KEM variants that the benchmark covers, with their sizes in bytes."""
from dataclasses import dataclass

FAMILIES = ("hqc", "bike", "mceliece", "mlkem")

_BUILD_OPTIONS = {
    "hqc": "OQS_ENABLE_KEM_HQC",
    "bike": "OQS_ENABLE_KEM_BIKE",
    "mceliece": "OQS_ENABLE_KEM_CLASSIC_MCELIECE",
    "mlkem": "OQS_ENABLE_KEM_ML_KEM",
}


class UnknownFamilyError(ValueError):
    """The requested family is not part of the benchmark."""


class MissingKemError(RuntimeError):
    """liboqs was built without a KEM that the benchmark needs."""


@dataclass(frozen=True)
class Variant:
    family: str
    name: str
    level: int
    public_key: int
    secret_key: int
    ciphertext: int


def _mceliece(params: str, level: int, public_key: int, secret_key: int, ciphertext: int):
    # The "f" variants differ only in key generation.
    return tuple(
        Variant("mceliece", f"Classic-McEliece-{params}{suffix}",
                level, public_key, secret_key, ciphertext)
        for suffix in ("", "f")
    )


VARIANTS = (
    Variant("hqc", "HQC-1", 1, 2241, 32, 4433),
    Variant("hqc", "HQC-3", 3, 4514, 32, 8978),
    Variant("hqc", "HQC-5", 5, 7237, 32, 14421),
    Variant("bike", "BIKE-L1", 1, 1541, 5223, 1573),
    Variant("bike", "BIKE-L3", 3, 3083, 10105, 3115),
    Variant("bike", "BIKE-L5", 5, 5122, 16494, 5154),
    *_mceliece("348864", 1, 261120, 6492, 96),
    *_mceliece("460896", 3, 524160, 13608, 156),
    *_mceliece("6688128", 5, 1044992, 13932, 208),
    *_mceliece("6960119", 5, 1047319, 13948, 194),
    *_mceliece("8192128", 5, 1357824, 14120, 208),
    Variant("mlkem", "ML-KEM-512", 1, 800, 1632, 768),
    Variant("mlkem", "ML-KEM-768", 3, 1184, 2400, 1088),
    Variant("mlkem", "ML-KEM-1024", 5, 1568, 3168, 1568),
)


def select(families, oqs) -> tuple[Variant, ...]:
    """Return the variants of the given families, failing if any is unavailable."""
    unknown = sorted(set(families) - set(FAMILIES))
    if unknown:
        raise UnknownFamilyError(f"unknown families: {', '.join(unknown)}")

    selected = tuple(v for v in VARIANTS if v.family in families)
    enabled = set(oqs.get_enabled_kem_mechanisms())
    missing = [v for v in selected if v.name not in enabled]
    if missing:
        options = sorted({f"-D{_BUILD_OPTIONS[v.family]}=ON" for v in missing})
        names = ", ".join(v.name for v in missing)
        raise MissingKemError(f"missing KEMs: {names}; build liboqs with {' '.join(options)}")
    return selected
