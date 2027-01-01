# Security policy

Code Bench is research and educational software. It is not meant to protect real data: do not use it, or the keys it generates, for that.

## Reporting a vulnerability

Please report it privately through [GitHub's vulnerability reporting](https://github.com/acostacrypto/code-bench/security/advisories/new), not in a public issue. Include the commit, the steps to reproduce it and what an attacker gains. Do not include real keys or credentials.

Fixes go into `main` and the next release. Older releases are not patched. No response time is promised.

## Scope

In scope: the code, the Dockerfile and the CI workflow of this repository.

Not vulnerabilities of this project:

- The weakness of `educational/`. It is insecure on purpose, with tiny parameters.
- Flaws in the algorithms or in liboqs. Report those to [liboqs](https://github.com/open-quantum-safe/liboqs/security). If one affects a version pinned here, a report telling us is welcome.

## Known exceptions

The CI ignores the advisories listed, with their reasons, in the [workflow](.github/workflows/ci.yml).
