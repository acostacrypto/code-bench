# Code Bench

A reproducible test bench for code-based post-quantum key encapsulation mechanisms (KEMs): HQC, BIKE and Classic McEliece, with ML-KEM as a lattice baseline.

## Status

Early stage. The repository currently provides a command line to measure keygen, encapsulation and decapsulation, and to summarise the results. The analysis notebook and the educational module are not implemented yet.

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

It includes `liboqs-python` 0.17.0, installed from a hash-pinned [requirements file](requirements.txt), and pytest for the tests. APT packages are not pinned, so rebuilds are not bit-for-bit identical.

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

## Security

This is research and educational software. The post-quantum libraries used here are experimental. Do not use it to protect real data or secrets, and do not commit keys, credentials or sensitive results.

Classic McEliece is benchmarked like the other families. liboqs disables it by default and has scheduled its removal, so it must be enabled explicitly at build time.

## License

[MIT](LICENSE)
