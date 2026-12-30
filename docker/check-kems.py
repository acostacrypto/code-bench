#!/usr/bin/env python3
"""Fail if the installed liboqs lacks any KEM that the benchmark needs."""
import ctypes
import os
import sys

EXPECTED = (
    [f"HQC-{level}" for level in (1, 3, 5)]
    + [f"BIKE-L{level}" for level in (1, 3, 5)]
    + [
        f"Classic-McEliece-{params}{suffix}"
        for params in ("348864", "460896", "6688128", "6960119", "8192128")
        for suffix in ("", "f")
    ]
    + [f"ML-KEM-{size}" for size in (512, 768, 1024)]
)


def main() -> int:
    library = os.path.join(os.environ.get("OQS_INSTALL_PATH", "/opt/oqs"), "lib", "liboqs.so")
    oqs = ctypes.CDLL(library)
    oqs.OQS_version.restype = ctypes.c_char_p
    missing = [name for name in EXPECTED if not oqs.OQS_KEM_alg_is_enabled(name.encode())]

    version, found = oqs.OQS_version().decode(), len(EXPECTED) - len(missing)
    print(f"liboqs {version}: {found}/{len(EXPECTED)} KEMs enabled")
    if missing:
        print("Missing KEMs: " + ", ".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
