"""The only module that imports `oqs`.

liboqs-python clones and builds liboqs when it cannot load it, so the library
is checked before the wrapper is imported.
"""
import ctypes
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

LIBOQS_VERSION = "0.17.0"
DEFAULT_INSTALL_PATH = "/opt/oqs"


class LiboqsError(RuntimeError):
    """The pinned liboqs is not available."""


def _library_version(library: Path) -> str:
    if not library.is_file():
        raise LiboqsError(f"liboqs not found at {library}; set OQS_INSTALL_PATH")
    try:
        handle = ctypes.CDLL(str(library))
    except OSError as error:
        raise LiboqsError(f"cannot load {library}: {error}") from error
    handle.OQS_version.restype = ctypes.c_char_p
    return handle.OQS_version().decode()


def _require_version(found: str) -> None:
    if found != LIBOQS_VERSION:
        raise LiboqsError(f"expected liboqs {LIBOQS_VERSION}, found {found}")


def _warnings_only(record: logging.LogRecord) -> bool:
    return record.levelno >= logging.WARNING


def load_oqs():
    """Return the `oqs` module, or raise LiboqsError without downloading anything."""
    prefix = os.environ.setdefault("OQS_INSTALL_PATH", DEFAULT_INSTALL_PATH)
    _require_version(_library_version(Path(prefix, "lib", "liboqs.so")))

    # The wrapper logs an informational line to stdout when imported.
    logging.getLogger("oqs.oqs").addFilter(_warnings_only)
    import oqs

    # The wrapper prefers a system-wide liboqs over OQS_INSTALL_PATH.
    _require_version(oqs.oqs_version())
    return oqs


@dataclass(frozen=True)
class RoundTrip:
    """Outcome of one round-trip: sizes in bytes only, never keys or secrets."""

    ok: bool
    public_key: int
    secret_key: int
    ciphertext: int
    shared_secret: int


def round_trip(oqs, name: str, tamper: Callable[[bytes], bytes] | None = None) -> RoundTrip:
    """Run keygen, encaps and decaps; `tamper` alters the ciphertext before decaps."""
    with oqs.KeyEncapsulation(name) as instance:
        public_key = instance.generate_keypair()
        secret_key_length = len(instance.export_secret_key())
        ciphertext, sent = instance.encap_secret(public_key)
        received = instance.decap_secret(tamper(ciphertext) if tamper else ciphertext)
    return RoundTrip(
        ok=received == sent,
        public_key=len(public_key),
        secret_key=secret_key_length,
        ciphertext=len(ciphertext),
        shared_secret=len(sent),
    )
