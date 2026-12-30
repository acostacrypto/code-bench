"""The only module that imports `oqs`.

liboqs-python clones and builds liboqs when it cannot load it, so the library
is checked before the wrapper is imported.
"""
import ctypes
import os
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


def load_oqs():
    """Return the `oqs` module, or raise LiboqsError without downloading anything."""
    prefix = os.environ.setdefault("OQS_INSTALL_PATH", DEFAULT_INSTALL_PATH)
    _require_version(_library_version(Path(prefix, "lib", "liboqs.so")))

    import oqs

    # The wrapper prefers a system-wide liboqs over OQS_INSTALL_PATH.
    _require_version(oqs.oqs_version())
    return oqs
