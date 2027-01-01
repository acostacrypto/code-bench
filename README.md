# Code Bench

A reproducible test bench for code-based post-quantum key encapsulation mechanisms (KEMs): HQC, BIKE and Classic McEliece, with ML-KEM as a lattice baseline.

## Status

The repository provides a command line to measure keygen, encapsulation and decapsulation, a notebook that analyses the results, and the report of a first campaign. An educational module shows a toy McEliece step by step, with its [mathematical explanation](educational/README.md).

## Planned features

- Real key generation, encapsulation and decapsulation through [liboqs](https://github.com/open-quantum-safe/liboqs)
- Comparison of key and ciphertext sizes and operation times, with raw data and environment metadata
- Reproducible analysis and plots
- An isolated, deliberately insecure toy McEliece implementation for learning

## Getting started

Requires Docker with BuildKit and Internet access.

```bash
docker build -t code-bench:local .
```

```bash
docker run --rm -it -v "$PWD:/work" -w /work code-bench:local
```

The image builds liboqs 0.17.0 from a pinned commit, with Classic McEliece enabled, and fails to build if any of the benchmarked KEMs is missing. To run that check again:

```bash
docker run --rm code-bench:local check-kems
```

It includes `liboqs-python` 0.17.0, installed from a hash-pinned [requirements file](requirements.txt), and pytest for the tests. APT packages are not pinned, and the image installs the pending Ubuntu updates, so rebuilds are not bit-for-bit identical.

Run the tests without network access:

```bash
docker run --rm --network none -v "$PWD:/work:ro" -w /work -e PYTHONDONTWRITEBYTECODE=1 code-bench:local pytest
```

## Usage

The commands run the sources of the repository mounted at `/work`. `--user` keeps the result files owned by you.

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" code-bench:local codebench list
```

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" code-bench:local codebench run --iterations 200 --warmup 10 --conditions "mains power, best performance" --out results/run-001
```

```bash
docker run --rm --network none -v "$PWD:/work" -w /work code-bench:local codebench summary results/run-001
```

`run` writes `samples.csv` and `run.json` into a new directory and never overwrites one. `--families` limits it to some of `hqc,bike,mceliece,mlkem`. Exit codes: 0 success, 1 round-trip failure, 2 invalid usage or environment. Timings describe one machine and one set of versions; they are not a measure of security.

## Analysis

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" code-bench:local codebench-analyze results/run-001 results/run-002 results/run-003
```

This runs [the notebook](analysis/analysis.ipynb) on one directory per session and writes `summary.csv`, three figures and the executed notebook to `results/analysis/`. It reports medians, interquartile ranges, 95 % bootstrap intervals and the variation between sessions, and refuses to mix runs made with different builds, machines or parameters.

## Educational module

[`educational/`](educational) is a toy McEliece over binary Goppa codes, in pure Python and with parameters far too small to be secure; its [README](educational/README.md) explains the mathematics. This shows one encryption and decryption step by step:

```bash
docker run --rm --network none -v "$PWD:/work:ro" -w /work -e PYTHONDONTWRITEBYTECODE=1 code-bench:local python -m educational
```

`--m` (up to 8), `--t` and `--seed` change the code and the run. The benchmark does not use this module.

## Results

[Campaign v0.1.0](docs/campaigns/v0.1.0/README.md): method, results and threats to validity of three sessions on an Intel Core i7-1355U laptop under WSL2. The raw samples are attached to the release.

## Security

This is research and educational software. The post-quantum libraries used here are experimental. Do not use it to protect real data or secrets, and do not commit keys, credentials or sensitive results.

The CI fails on high-severity findings of [bandit](https://github.com/PyCQA/bandit), on known vulnerabilities in the pinned Python packages (pip-audit) and on secrets anywhere in the history ([gitleaks](https://github.com/gitleaks/gitleaks)). One Pillow advisory without a fixed release is excepted, as explained in the [workflow](.github/workflows/ci.yml). The CI also publishes an SBOM of the image (Syft) as the `sbom` artifact and fails on high or critical findings in it (Trivy). liboqs is listed in the SBOM through a [declared entry](docker/liboqs.cdx.json), but none of these scanners is known to check it for vulnerabilities: follow its advisories.

Classic McEliece is benchmarked like the other families. liboqs disables it by default and has scheduled its removal, so it must be enabled explicitly at build time.

## License

[MIT](LICENSE)
