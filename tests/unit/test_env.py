"""Environment metadata recorded with every run."""
from codebench import env

CPUINFO = """processor\t: 0
model name\t: Example CPU
flags\t\t: fpu sse2 aes avx2 bmi2 hypervisor
processor\t: 1
model name\t: Example CPU
"""
HEADER = """#define OQS_VERSION_TEXT "0.17.0"
#define OQS_COMPILE_BUILD_TARGET "x86_64-Linux"
#define OQS_DIST_BUILD 1
/* #undef OQS_LIBJADE_BUILD */
#define OQS_OPT_TARGET "generic"
#define OQS_USE_OPENSSL 1
"""


def test_cpu(tmp_path):
    path = tmp_path / "cpuinfo"
    path.write_text(CPUINFO)

    assert env.cpu(path) == {"model": "Example CPU", "extensions": ["aes", "avx2", "bmi2"]}


def test_cpu_on_arm_is_identified_by_its_codes(tmp_path):
    path = tmp_path / "cpuinfo"
    path.write_text("processor\t: 0\nFeatures\t: fp asimd aes sha3\n"
                    "CPU implementer\t: 0x41\nCPU part\t: 0xd49\n")

    assert env.cpu(path) == {"model": "ARM implementer 0x41, part 0xd49",
                             "extensions": ["aes", "asimd", "sha3"]}


def test_memory(tmp_path):
    path = tmp_path / "meminfo"
    path.write_text("MemTotal:        7990364 kB\nMemFree: 1 kB\n")

    assert env.memory_total_kib(path) == 7990364


def test_build_options(tmp_path):
    path = tmp_path / "oqsconfig.h"
    path.write_text(HEADER)

    assert env.build_options(path) == {
        "OQS_COMPILE_BUILD_TARGET": "x86_64-Linux",
        "OQS_DIST_BUILD": "1",
        "OQS_OPT_TARGET": "generic",
        "OQS_USE_OPENSSL": "1",
    }


def test_missing_sources_give_null_not_a_guess(tmp_path):
    missing = tmp_path / "missing"

    assert env.cpu(missing) == {"model": None, "extensions": []}
    assert env.memory_total_kib(missing) is None
    assert env.build_options(missing) == {}
    assert env.repository_commit(missing) is None


def test_commit_from_loose_ref(tmp_path):
    (tmp_path / ".git" / "refs" / "heads").mkdir(parents=True)
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (tmp_path / ".git" / "refs" / "heads" / "main").write_text("a" * 64 + "\n")

    assert env.repository_commit(tmp_path) == "a" * 64


def test_commit_from_packed_ref_and_detached_head(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (tmp_path / ".git" / "packed-refs").write_text(f"# pack-refs\n{'b' * 40} refs/heads/main\n")
    assert env.repository_commit(tmp_path) == "b" * 40

    (tmp_path / ".git" / "HEAD").write_text("c" * 40 + "\n")
    assert env.repository_commit(tmp_path) == "c" * 40
