# Code Bench

[![CI](https://github.com/acostacrypto/code-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/acostacrypto/code-bench/actions/workflows/ci.yml)

**What do the code-based post-quantum key exchanges actually cost?** Code Bench measures HQC, BIKE and Classic McEliece with one harness, against ML-KEM as a lattice baseline, and publishes the raw data behind every figure.

## What the measurements show

Security level 1 on an Intel Core i7-1355U laptop, liboqs 0.17.0, called from Python. Sizes in bytes, median times in microseconds.

| Level 1 variant | Public key | Ciphertext | keygen | encaps | decaps |
|---|---:|---:|---:|---:|---:|
| HQC-1 | 2,241 | 4,433 | 28.1 | 44.1 | 104.2 |
| BIKE-L1 | 1,541 | 1,573 | 133.6 | 35.4 | 442.6 |
| Classic-McEliece-348864f | 261,120 | 96 | 22,019.2 | 44.7 | 135.1 |
| ML-KEM-512 | 800 | 768 | 20.5 | 12.9 | 11.5 |

- **No code-based family wins everywhere.** HQC generates keys fastest, BIKE sends the fewest bytes but decapsulates slowest, and Classic McEliece has tiny ciphertexts and public keys of up to 1.36 MB.
- **Measuring from Python can hide the answer.** HQC and Classic McEliece seem to encapsulate equally fast above. The wrapper copies the public key on every call: against liboqs' own benchmark in C, on another machine, [McEliece encapsulation took 2 to 3.5 times as long from Python](docs/speed_kem/README.md), and in C it was about 3 times as fast as HQC.
- **The processor changes the ranking.** On ARM64, liboqs has optimised code for ML-KEM only, and [Classic McEliece encapsulates fastest of the three](docs/campaigns/arm64-2027-01-02/README.md) at every level.
- **No failure is not a zero failure rate.** One million BIKE-L1 round-trips without a decryption failure [only bound the rate below 3·10⁻⁶](docs/dfr/README.md).

![Median time of each operation for each variant, on a logarithmic scale](docs/campaigns/v0.1.0/times.png)

Full reports, with method and threats to validity: [x86_64 campaign](docs/campaigns/v0.1.0/README.md), [ARM64 campaign](docs/campaigns/arm64-2027-01-02/README.md), [overhead of Python](docs/speed_kem/README.md), [decryption failures](docs/dfr/README.md). Speed is not a measure of security.

## Why the numbers can be checked

- **Pinned builds.** liboqs is compiled from a fixed commit; Python packages are pinned by hash, container images by digest and GitHub Actions by commit.
- **Traceable runs.** Each run records CPU, compiler, build options and commit. Samples are checked against a fixed schema, so keys and secrets are not written to disk.
- **No mixing.** The analysis refuses to combine runs from different builds, machines or parameters.
- **Reports under test.** The result tables of the campaign and experiment reports are checked against their data, and the raw campaign samples are attached to releases with checksums.
- **Gated changes.** Merging into `main` requires a pull request with lint, tests without network, bandit, pip-audit, gitleaks, an SBOM (Syft) and an image scan (Trivy) passing.

## Inside the repository

| Path | Content |
|---|---|
| [`src/codebench/`](src/codebench) | Command line, timing loop, result schema and environment metadata |
| [`analysis/`](analysis) | Statistics, figures, the notebook and the experiments |
| [`educational/`](educational) | McEliece over binary Goppa codes written from scratch, with Patterson's decoder and two attacks on it ([explained here](educational/README.md)) |
| [`Dockerfile`](Dockerfile), [`docker/`](docker) | The image that builds and runs everything |
| [`docs/`](docs) | Campaign and experiment reports |
| [`tests/`](tests) | Unit and integration tests |

## Requirements

- Docker with BuildKit, and Internet access to build the image.
- Git with support for SHA-256 repositories.
- A POSIX shell on Linux or WSL2. The project is tested on linux/amd64. On linux/arm64 it is checked by the [ARM64 campaign](#arm64), which pull requests do not run.

## Quick start

These commands go from a clean clone to the analysis of a reduced campaign. Run them in order, in the same shell.

```bash
git clone https://github.com/acostacrypto/code-bench.git
```

```bash
cd code-bench
```

```bash
docker build -t code-bench:local .
```

The image builds liboqs 0.17.0 from a pinned commit, with Classic McEliece enabled, and fails to build if any of the benchmarked KEMs is missing. Run the tests without network access:

```bash
docker run --rm --network none -v "$PWD:/work:ro" -w /work -e PYTHONDONTWRITEBYTECODE=1 code-bench:local pytest
```

Measure three short sessions of every variant:

```bash
for i in 1 2 3; do
  docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
    code-bench:local codebench run --iterations 20 --warmup 2 --seed "$i" --out "results/quick-$i"
done
```

Analyse them:

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
  code-bench:local codebench-analyze results/quick-1 results/quick-2 results/quick-3
```

The table, the figures and the executed notebook are in `results/analysis/`. A reduced campaign only shows that everything works: its samples are too few to compare the algorithms.

## Usage

The commands run the sources of the repository mounted at `/work`. `--user` keeps the result files owned by you.

List the variants and their sizes in bytes:

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
  code-bench:local codebench list
```

Print the median and interquartile range of one run:

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
  code-bench:local codebench summary results/quick-1
```

`run` writes `samples.csv` and `run.json` into a new directory and never overwrites one. `--families` limits it to some of `hqc,bike,mceliece,mlkem`. Exit codes: 0 success, 1 round-trip failure, 2 invalid usage or environment. Timings describe one machine and one set of versions; they are not a measure of security.

## Full campaign

Three sessions of 200 iterations, as in the [published campaign](docs/campaigns/v0.1.0/README.md). Plug the computer in, close other programs and describe your own conditions in `--conditions`.

```bash
for i in 1 2 3; do
  docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
    code-bench:local codebench run --iterations 200 --warmup 10 --seed "$i" \
    --conditions "mains power, idle, session $i" --out "results/run-00$i"
done
```

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
  code-bench:local codebench-analyze results/run-001 results/run-002 results/run-003
```

This runs [the notebook](analysis/analysis.ipynb) on one directory per session and replaces the contents of `results/analysis/`: `summary.csv`, three figures and the executed notebook. It reports medians, interquartile ranges, 95 % bootstrap intervals and the variation between sessions, and refuses to mix runs made with different builds, machines or parameters.

## Decryption failure rate

Round-trips with new keys, by default 10,000 of each BIKE variant, counting those whose two shared secrets differ. Without failures the report is an upper bound, about `3/N` for `N` trials, never a rate of zero. That bound is very far from the failure rates that the designs claim. [Results](docs/dfr/README.md).

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
  -e PYTHONPATH=/work/src -e PYTHONDONTWRITEBYTECODE=1 \
  code-bench:local python analysis/dfr.py --out results/dfr.json
```

## Overhead of Python

The times of `codebench` include what `liboqs-python` adds to liboqs. To quantify it, an optional image includes `speed_kem`, liboqs' own benchmark in C. This takes about 20 minutes with the machine otherwise idle. [Results](docs/speed_kem/README.md).

```bash
docker build --target speed -t code-bench:speed .
```

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" \
  -e PYTHONPATH=/work/src -e PYTHONDONTWRITEBYTECODE=1 \
  code-bench:speed python analysis/overhead.py --out results/overhead
```

## ARM64

The [ARM64 campaign workflow](.github/workflows/campaign-arm64.yml) runs three sessions on a GitHub-hosted ARM64 machine and publishes the data as an artifact of the run. Start it from the Actions tab. Data of different architectures are analysed separately: the analysis refuses to mix them. [Results](docs/campaigns/arm64-2027-01-02/README.md).

## The image

It includes `liboqs-python` 0.17.0, installed from a hash-pinned [requirements file](requirements.txt), pytest and the analysis tools. APT packages are not pinned, and the image installs the pending Ubuntu updates, so rebuilds are not bit-for-bit identical. To check again that every benchmarked KEM is enabled:

```bash
docker run --rm code-bench:local check-kems
```

To open a shell in the image, with the repository mounted:

```bash
docker run --rm -it -v "$PWD:/work" -w /work code-bench:local
```

## Educational module

[`educational/`](educational) is a toy McEliece over binary Goppa codes, in pure Python and with parameters far too small to be secure; its [README](educational/README.md) explains the mathematics. This shows one encryption and decryption step by step:

```bash
docker run --rm --network none -v "$PWD:/work:ro" -w /work -e PYTHONDONTWRITEBYTECODE=1 code-bench:local python -m educational
```

`--m` (up to 8), `--t` and `--seed` change the code and the run. The benchmark does not use this module. Two more commands [attack the toy](educational/README.md#attacking-the-toy), by brute force and with Prange's decoder, and count its [decryption failures](educational/README.md#decryption-failures):

```bash
docker run --rm --network none -v "$PWD:/work:ro" -w /work -e PYTHONDONTWRITEBYTECODE=1 code-bench:local python -m educational.attacks --m 6 --t 4
```

```bash
docker run --rm --network none -v "$PWD:/work:ro" -w /work -e PYTHONDONTWRITEBYTECODE=1 code-bench:local python -m educational.dfr
```

## Security

This is research and educational software; [SECURITY.md](SECURITY.md) explains how to report a vulnerability. The post-quantum libraries used here are experimental. Do not use it to protect real data or secrets, and do not commit keys, credentials or sensitive results.

The CI fails on high-severity findings of [bandit](https://github.com/PyCQA/bandit), on known vulnerabilities in the pinned Python packages (pip-audit) and on secrets anywhere in the history ([gitleaks](https://github.com/gitleaks/gitleaks)). One Pillow advisory without a fixed release is excepted, as explained in the [workflow](.github/workflows/ci.yml). The CI also publishes an SBOM of the image (Syft) as the `sbom` artifact and fails on high or critical findings in it (Trivy). liboqs is listed in the SBOM through a [declared entry](docker/liboqs.cdx.json), but none of these scanners is known to check it for vulnerabilities: follow its advisories.

Classic McEliece is benchmarked like the other families. liboqs disables it by default and has scheduled its removal, so it must be enabled explicitly at build time.

## Citation

See [CITATION.cff](CITATION.cff); GitHub also offers it under "Cite this repository".

## License

[MIT](LICENSE)
