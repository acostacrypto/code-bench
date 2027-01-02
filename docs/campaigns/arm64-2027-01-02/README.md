# ARM64 campaign, 2027-01-02: method, results and threats to validity

The same harness and versions as [campaign v0.1.0](../v0.1.0/README.md), on an ARM64 machine. Its data are analysed on their own: times of different architectures are never combined.

- **liboqs has optimised code for ML-KEM only on ARM64.** HQC, BIKE and Classic McEliece run portable C, so their times say as much about the implementations available as about the algorithms.
- **Encapsulation:** Classic McEliece is the fastest of the three code-based families at every level, and HQC the slowest.
- **Key generation:** HQC is the fastest of the three, and Classic McEliece the slowest.
- **Decapsulation:** HQC is the fastest of the three. At level 3, BIKE and Classic McEliece take the same within the margin.

These are results for liboqs 0.17.0 on this machine. Speed is not a measure of security.

## Environment

| Element | Value |
|---|---|
| Machine | GitHub-hosted `ubuntu-24.04-arm` runner, a virtual machine |
| CPU | ARM implementer 0x41, part 0xd49 (Arm Neoverse N2), 4 logical CPUs |
| Memory | 16,324,120 KiB |
| System | kernel 7.0.0-1020-azure, aarch64 |
| liboqs | 0.17.0, commit `53cad902c0e2b9104de2497c0cf2c86d1f6a2b83` |
| liboqs build | GCC 13.3.0, portable build with run-time CPU detection, Classic McEliece enabled |
| liboqs-python, Python, OpenSSL | 0.17.0, 3.12.3, 3.0.13 |
| code-bench | commit `e759ee793687cf0a3c08316cd5f6c0e6e89a1624d5acf563c5f4f6de9de88aba` |

## Method

- Three sessions of 200 measured repetitions of all 19 variants after 10 discarded ones, with seeds 1, 2 and 3: 600 samples per variant and operation.
- The sessions ran one after another in one job of the [workflow](../../../.github/workflows/campaign-arm64.yml), on the same virtual machine.
- Timing, order of the variants and statistics as in [campaign v0.1.0](../v0.1.0/README.md#method).

**Reading differences.** Medians of the same variant moved by up to 4.5 % from one session to another, leaving aside Classic McEliece key generation without `f`. We draw no conclusion from differences of about 5 % or less.

The raw samples and their checksums are attached to [release arm64-2027-01-02](https://github.com/acostacrypto/code-bench/releases/tag/arm64-2027-01-02). [`summary.csv`](summary.csv) is computed from them. Sizes do not depend on the architecture.

## Times

Median in microseconds, with the interquartile range in brackets.

| Variant | keygen | encaps | decaps |
|---|---:|---:|---:|
| HQC-1 | 1,129.1 (1,123.2–1,134.1) | 2,206.9 (2,204.3–2,209.9) | 4,424.7 (4,420.9–4,429.9) |
| HQC-3 | 3,360.7 (3,353.4–3,367.4) | 6,645.3 (6,640.0–6,651.4) | 13,296.0 (13,289.6–13,302.7) |
| HQC-5 | 8,260.3 (8,252.3–8,271.3) | 16,414.3 (16,407.8–16,422.9) | 32,876.6 (32,867.4–32,889.7) |
| BIKE-L1 | 13,248.4 (13,241.3–13,260.5) | 688.0 (685.3–691.0) | 10,500.8 (10,496.2–10,506.9) |
| BIKE-L3 | 40,869.9 (40,857.6–40,886.4) | 2,079.2 (2,075.7–2,082.4) | 32,826.4 (32,764.4–32,899.0) |
| BIKE-L5 | 102,087.2 (102,070.3–102,107.9) | 5,195.5 (5,190.3–5,201.1) | 81,963.6 (81,947.3–81,983.6) |
| Classic-McEliece-348864 | 76,050.8 (38,921.9–113,360.1) | 99.4 (94.9–104.1) | 16,943.8 (16,936.4–16,953.2) |
| Classic-McEliece-348864f | 38,896.2 (38,873.4–38,924.2) | 98.5 (95.1–103.2) | 16,946.7 (16,939.5–16,956.3) |
| Classic-McEliece-460896 | 165,408.4 (110,750.1–274,897.9) | 173.3 (163.4–182.3) | 31,724.0 (31,714.0–31,740.0) |
| Classic-McEliece-460896f | 110,747.1 (110,509.0–111,020.9) | 170.1 (161.8–183.1) | 31,723.0 (31,713.3–31,737.9) |
| Classic-McEliece-6688128 | 443,958.8 (210,920.5–819,277.0) | 273.2 (258.7–292.8) | 60,763.0 (60,748.0–60,780.3) |
| Classic-McEliece-6688128f | 209,660.8 (209,203.8–210,268.8) | 267.5 (254.9–288.0) | 60,780.9 (60,764.9–60,798.9) |
| Classic-McEliece-6960119 | 382,544.6 (219,573.6–867,085.6) | 337.8 (325.2–354.7) | 58,840.3 (58,825.7–58,858.1) |
| Classic-McEliece-6960119f | 219,115.1 (218,719.1–219,539.5) | 338.5 (325.8–354.2) | 58,849.3 (58,835.6–58,866.0) |
| Classic-McEliece-8192128 | 541,282.0 (219,913.5–755,832.1) | 308.6 (297.1–324.3) | 74,281.4 (74,264.3–74,300.0) |
| Classic-McEliece-8192128f | 218,801.8 (218,369.2–219,256.3) | 310.0 (296.7–324.5) | 74,272.8 (74,257.7–74,291.9) |
| ML-KEM-512 | 37.3 (31.4–40.4) | 22.2 (21.4–22.8) | 17.9 (17.6–18.1) |
| ML-KEM-768 | 45.2 (39.0–48.4) | 28.2 (27.2–29.1) | 25.6 (25.4–26.0) |
| ML-KEM-1024 | 54.1 (47.5–57.2) | 36.9 (35.9–37.7) | 35.6 (35.3–36.0) |

![Median time of each operation for each variant, on a logarithmic scale](times.png)

## Relative to ML-KEM

Median time divided by that of ML-KEM at the same claimed level. This compares portable C with optimised code.

| Level | Variant | keygen | encaps | decaps |
|---|---|---:|---:|---:|
| 1 | HQC-1 | 30.2 | 99.4 | 247.7 |
| 1 | BIKE-L1 | 354.9 | 31.0 | 587.8 |
| 1 | Classic-McEliece-348864f | 1,041.9 | 4.4 | 948.6 |
| 3 | HQC-3 | 74.4 | 236.0 | 518.8 |
| 3 | BIKE-L3 | 904.7 | 73.8 | 1,281.0 |
| 3 | Classic-McEliece-460896f | 2,451.6 | 6.0 | 1,237.9 |
| 5 | HQC-5 | 152.6 | 445.2 | 924.8 |
| 5 | BIKE-L5 | 1,886.5 | 140.9 | 2,305.6 |
| 5 | Classic-McEliece-6960119f | 4,049.2 | 9.2 | 1,655.4 |

## Classic McEliece with and without `f`

Difference of each variant without `f` with respect to its `f` counterpart.

| Parameters | keygen, Q1 against `f` median | keygen median | encaps median | decaps median |
|---|---:|---:|---:|---:|
| 348864 | +0.1 % | +95.5 % | +0.9 % | +0.0 % |
| 460896 | +0.0 % | +49.4 % | +1.9 % | +0.0 % |
| 6688128 | +0.6 % | +111.8 % | +2.1 % | +0.0 % |
| 6960119 | +0.2 % | +74.6 % | -0.2 % | +0.0 % |
| 8192128 | +0.5 % | +147.4 % | -0.4 % | +0.0 % |

Without `f`, key generation starts again when a candidate key does not have the required form, so its times form steps. The median describes them poorly: use the figure. Encapsulation and decapsulation share their code, and differ here by less than 2.5 %.

![Every Classic McEliece key generation, one dot per repetition](keygen_mceliece.png)

## Variation between sessions

Largest difference between session medians within each family.

| Family | keygen | encaps | decaps |
|---|---:|---:|---:|
| hqc | 0.0 % | 0.1 % | 0.1 % |
| bike | 0.0 % | 0.3 % | 0.5 % |
| mceliece | 34.2 % | 3.5 % | 0.0 % |
| mlkem | 4.5 % | 2.6 % | 1.1 % |

## Decapsulation failures

There were no failures in 600 round-trips per variant, which bounds the failure rate of each below about 0.5 % (3/600, 95 % confidence). The [failure experiment](../../dfr/README.md) runs many more.

## Threats to validity

- A shared virtual machine: we do not control its load, frequency or placement.
- One job, so the three sessions do not show the variation between machines or days.
- Fixed costs of the Python wrapper are included. They weigh on ML-KEM and on Classic McEliece encapsulation, which copies the public key: see [what Python adds](../../speed_kem/README.md), measured on x86_64.
- Which implementations liboqs contains was checked in a build of the same source and options: the optimised ones for aarch64 are those of ML-KEM.
- Security levels and claims are as in [campaign v0.1.0](../v0.1.0/README.md#threats-to-validity).
