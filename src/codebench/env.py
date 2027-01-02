"""Describe the machine and builds behind a run. Unknown values are null.

Host and user names are deliberately not collected.
"""
import os
import platform
import re
import ssl
from pathlib import Path

# CPU extensions that the liboqs implementations can use.
_EXTENSIONS = {
    "aes", "avx", "avx2", "avx512f", "avx512bw", "bmi1", "bmi2", "pclmulqdq", "popcnt",
    "vaes", "vpclmulqdq", "asimd", "sha3",
}
_DEFINE = re.compile(r"^#define (OQS_(?:COMPILE\w*|DIST\w*|OPT_TARGET|USE_OPENSSL)) (.+)$", re.M)


def _read(path: Path) -> str:
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def cpu(path: Path = Path("/proc/cpuinfo")) -> dict:
    fields = {}
    for line in _read(path).splitlines():
        key, _, value = line.partition(":")
        fields.setdefault(key.strip(), value.strip())
    flags = fields.get("flags") or fields.get("Features") or ""
    model = fields.get("model name")
    if not model and "CPU part" in fields:  # ARM gives numeric codes instead of a name
        model = f"ARM implementer {fields.get('CPU implementer')}, part {fields['CPU part']}"
    return {
        "model": model,
        "extensions": sorted(_EXTENSIONS & set(flags.split())),
    }


def memory_total_kib(path: Path = Path("/proc/meminfo")) -> int | None:
    match = re.search(r"^MemTotal:\s+(\d+) kB", _read(path), re.M)
    return int(match[1]) if match else None


def build_options(header: Path) -> dict[str, str]:
    return {name: value.strip('"') for name, value in _DEFINE.findall(_read(header))}


def repository_commit(root: Path) -> str | None:
    """Commit checked out at `root`, read without needing git."""
    git = Path(root) / ".git"
    head = _read(git / "HEAD").strip()
    if not head.startswith("ref: "):
        return head or None
    ref = head.removeprefix("ref: ")
    if loose := _read(git / ref).strip():
        return loose
    for line in _read(git / "packed-refs").splitlines():
        commit, _, name = line.partition(" ")
        if name == ref:
            return commit
    return None


def collect(oqs) -> dict:
    """Metadata for run.json."""
    prefix = Path(os.environ["OQS_INSTALL_PATH"])
    return {
        "liboqs": {
            "version": oqs.oqs_version(),
            "commit": os.environ.get("CODEBENCH_LIBOQS_REF"),
            "compiler": _read(prefix / "compiler.txt").strip() or None,
            "build_options": build_options(prefix / "include" / "oqs" / "oqsconfig.h"),
        },
        "liboqs_python": oqs.oqs_python_version(),
        "python": platform.python_version(),
        "openssl": ssl.OPENSSL_VERSION,
        "cpu": cpu(),
        "logical_cpus": os.cpu_count(),
        "memory_total_kib": memory_total_kib(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "repository_commit": repository_commit(Path(__file__).parents[2]),
    }
