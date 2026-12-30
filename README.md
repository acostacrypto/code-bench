# Code Bench

A reproducible test bench for code-based post-quantum key encapsulation mechanisms (KEMs): HQC, BIKE and Classic McEliece, with ML-KEM as a lattice baseline.

## Status

Early stage. The repository currently provides the build environment and the design documents. Benchmarks, Python bindings and the educational module are not implemented yet.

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

`liboqs-python` is not included yet. APT packages are not pinned, so rebuilds are not bit-for-bit identical.

## Documentation

- [Project plan](docs/PLANNING.md)
- [Backlog](docs/BACKLOG.md)
- [Specification (Spec-Driven Development)](docs/SDD.md)

## Security

This is research and educational software. The post-quantum libraries used here are experimental. Do not use it to protect real data or secrets, and do not commit keys, credentials or sensitive results.

Classic McEliece is benchmarked like the other families. liboqs disables it by default and has scheduled its removal, so it must be enabled explicitly at build time.

## License

[MIT](LICENSE)
