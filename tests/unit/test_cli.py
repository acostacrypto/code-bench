"""Command line: list, run, summary and their exit codes (FR-01 to FR-05)."""
import json

import pytest

from codebench import cli, kem, registry, results
from codebench.bench import Sample


class FakeKem:
    def __init__(self, oqs, name):
        self.oqs, self.name = oqs, name

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def generate_keypair(self):
        return b"public-key-bytes"

    def encap_secret(self, public_key):
        return b"ciphertext-bytes", b"shared-secret-bytes"

    def decap_secret(self, ciphertext):
        return b"other" if self.name in self.oqs.broken else b"shared-secret-bytes"


class FakeOqs:
    def __init__(self, broken=(), missing=()):
        self.broken, self.missing = set(broken), set(missing)

    def get_enabled_kem_mechanisms(self):
        return tuple(v.name for v in registry.VARIANTS if v.name not in self.missing)

    def KeyEncapsulation(self, name):
        return FakeKem(self, name)


@pytest.fixture
def fake(monkeypatch):
    def install(**kwargs):
        oqs = FakeOqs(**kwargs)
        monkeypatch.setattr(kem, "load_oqs", lambda: oqs)
        monkeypatch.setattr(cli.env, "collect", lambda _: {"liboqs": {"version": "0.17.0"}})

    install()
    return install


def run(out, *extra):
    return cli.main(["run", "--families", "mlkem", "--iterations", "3", "--warmup", "1",
                     "--out", str(out), *extra])


def test_list_shows_every_variant_with_level_and_sizes(fake, capsys):
    assert cli.main(["list"]) == 0

    lines = capsys.readouterr().out.splitlines()
    rows = {line.split()[0]: line.split()[1:] for line in lines[1:]}
    assert set(rows) == {v.name for v in registry.VARIANTS}
    assert rows["HQC-1"] == ["hqc", "1", "2241", "32", "4433"]


def test_missing_kem_exits_2_and_names_the_build_option(fake, capsys):
    fake(missing={"Classic-McEliece-348864"})

    assert cli.main(["list"]) == 2
    assert "OQS_ENABLE_KEM_CLASSIC_MCELIECE=ON" in capsys.readouterr().err


def test_run_writes_a_complete_run(fake, tmp_path):
    assert run(tmp_path / "run", "--seed", "5", "--conditions", "mains power") == 0

    metadata, samples = results.read_run(tmp_path / "run")
    assert len(samples) == 3 * 3 * 3
    assert metadata["conditions"] == "mains power"
    assert metadata["parameters"] == {
        "iterations": 3, "warmup": 1, "seed": 5, "families": ["mlkem"],
        "variants": ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"],
    }
    written = (tmp_path / "run" / "samples.csv").read_text()
    written += json.dumps(metadata)
    assert "secret-bytes" not in written and "key-bytes" not in written


def test_failed_round_trip_is_recorded_and_exits_1(fake, tmp_path, capsys):
    fake(broken={"ML-KEM-768"})

    assert run(tmp_path / "run") == 1
    _, samples = results.read_run(tmp_path / "run")
    assert {s.variant for s in samples if not s.ok} == {"ML-KEM-768"}
    assert "ML-KEM-768" in capsys.readouterr().err


@pytest.mark.parametrize(
    "arguments",
    [
        ["run", "--out", "x", "--families", "frodo"],
        ["run", "--out", "x", "--iterations", "0"],
        ["run"],
        ["summary", "does-not-exist"],
        ["unknown"],
    ],
)
def test_invalid_usage_exits_2(fake, tmp_path, monkeypatch, arguments):
    monkeypatch.chdir(tmp_path)

    assert cli.main(arguments) == 2
    assert not (tmp_path / "x").exists()


def test_existing_output_exits_2(fake, tmp_path, capsys):
    assert run(tmp_path / "run") == 0

    assert run(tmp_path / "run") == 2
    assert "run" in capsys.readouterr().err


def test_unavailable_liboqs_exits_2(monkeypatch, capsys):
    def unavailable():
        raise kem.LiboqsError("liboqs not found")

    monkeypatch.setattr(kem, "load_oqs", unavailable)

    assert cli.main(["list"]) == 2
    assert "liboqs not found" in capsys.readouterr().err


def test_summary_reports_median_iqr_and_failures(tmp_path, capsys):
    samples = [Sample("mlkem", "ML-KEM-512", "decaps", i, ns, i != 4)
               for i, ns in enumerate([1000, 2000, 3000, 4000, 100000])]
    results.write_run(tmp_path / "run", samples, {}, {})

    assert cli.main(["summary", str(tmp_path / "run")]) == 1
    row = capsys.readouterr().out.splitlines()[-1].split()
    assert row == ["ML-KEM-512", "decaps", "5", "3.0", "2.0", "1"]


@pytest.mark.parametrize("arguments", [["--help"], ["list", "--help"], ["run", "--help"],
                                       ["summary", "--help"]])
def test_help(arguments, capsys):
    assert cli.main(arguments) == 0
    assert "usage: codebench" in capsys.readouterr().out
