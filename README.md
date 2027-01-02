# Code Bench

A reproducible test bench for code-based post-quantum key encapsulation mechanisms (KEMs): HQC, BIKE and Classic McEliece, with ML-KEM as a lattice baseline.

## What it does

- Generates keys, encapsulates and decapsulates through [liboqs](https://github.com/open-quantum-safe/liboqs), checking every round-trip.
- Records key and ciphertext sizes and operation times, with raw samples and environment metadata.
- Analyses the sessions of a campaign with a notebook: tables and figures.
- Includes a deliberately insecure toy McEliece, for learning, with its [mathematical explanation](educational/README.md).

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

## Results

[Campaign v0.1.0](docs/campaigns/v0.1.0/README.md): method, results and threats to validity of three sessions on an Intel Core i7-1355U laptop under WSL2. The raw samples are attached to the release.

[ARM64 campaign](docs/campaigns/arm64-2027-01-02/README.md): the same harness on an ARM64 virtual machine, where liboqs has no optimised code for HQC, BIKE or Classic McEliece.

## Security

This is research and educational software; [SECURITY.md](SECURITY.md) explains how to report a vulnerability. The post-quantum libraries used here are experimental. Do not use it to protect real data or secrets, and do not commit keys, credentials or sensitive results.

The CI fails on high-severity findings of [bandit](https://github.com/PyCQA/bandit), on known vulnerabilities in the pinned Python packages (pip-audit) and on secrets anywhere in the history ([gitleaks](https://github.com/gitleaks/gitleaks)). One Pillow advisory without a fixed release is excepted, as explained in the [workflow](.github/workflows/ci.yml). The CI also publishes an SBOM of the image (Syft) as the `sbom` artifact and fails on high or critical findings in it (Trivy). liboqs is listed in the SBOM through a [declared entry](docker/liboqs.cdx.json), but none of these scanners is known to check it for vulnerabilities: follow its advisories.

Classic McEliece is benchmarked like the other families. liboqs disables it by default and has scheduled its removal, so it must be enabled explicitly at build time.

## Citation

See [CITATION.cff](CITATION.cff); GitHub also offers it under "Cite this repository".

## License

[MIT](LICENSE)
