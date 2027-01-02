# Campaign v0.1.0: method, results and threats to validity

HQC, BIKE and Classic McEliece measured with one harness on one laptop, with ML-KEM as a lattice baseline.

- **HQC** has the fastest key generation of the three code-based families, and decapsulates faster than BIKE at every level.
- **BIKE** needs the fewest bytes on the wire of the three and encapsulates faster than HQC, but its decapsulation is the slowest of all.
- **Classic McEliece** has the smallest ciphertexts, and its decapsulation time barely changes with the level. It pays for that with public keys of 261 kB to 1.36 MB and key generation of 22 to 135 ms.
- **ML-KEM** is faster than all of them in every operation and smaller on the wire. The closest in size is BIKE, with 2.0 to 3.3 times as many bytes.

These are results for liboqs 0.17.0 on this machine, not for the algorithms in general. Speed is not a measure of security.

## Where the numbers come from

Every table of results on this page is computed from [`summary.csv`](summary.csv) or, for sizes, from the [variant registry](../../../src/codebench/registry.py); a [test](../../../tests/unit/test_campaign_report.py) recomputes them and fails if one differs. `summary.csv` comes from the raw samples, attached with their checksums to [release v0.1.0](https://github.com/acostacrypto/code-bench/releases/tag/v0.1.0).

To rebuild the table and the figures, download the assets into an empty directory of the repository, for example `results/v0.1.0`, and run there:

```bash
sha256sum -c SHA256SUMS
```

```bash
tar -xzf code-bench-v0.1.0-data.tar.gz
```

Then, from the root of the repository, with the image [built](../../../README.md#quick-start):

```bash
docker run --rm --network none -v "$PWD:/work" -w /work --user "$(id -u):$(id -g)" code-bench:local sh -c 'codebench-analyze results/v0.1.0/run-*'
```

The result is `results/analysis/summary.csv`, which must be identical to the one on this page.

## Environment

| Element | Value |
|---|---|
| CPU | 13th Gen Intel Core i7-1355U, 12 logical CPUs |
| Memory visible to WSL2 | 7,990,368 KiB |
| System | WSL2, kernel 6.6.114.1-microsoft-standard-WSL2, x86_64 |
| liboqs | 0.17.0, commit `53cad902c0e2b9104de2497c0cf2c86d1f6a2b83` |
| liboqs build | GCC 13.3.0, portable build with run-time CPU detection, Classic McEliece enabled |
| liboqs-python, Python, OpenSSL | 0.17.0, 3.12.3, 3.0.13 |
| code-bench | commit `8ed0e6a48192499b9b7497898959e735fa80292ec95e32f4c4ed884cc519cb0a` |

These values are from the `run.json` of session 1. The other two sessions differ only in the visible memory, by a few KiB. The analysis refuses to combine sessions whose CPU, architecture, liboqs, code-bench commit, iterations or variants differ.

## Method

- Three sessions, each with 200 measured repetitions of all 19 variants after 10 discarded ones: 600 samples per variant and operation.
- Each repetition runs every variant once, in a random order. The seed fixes that order, and each session used a different one (1, 2 and 3). It does not affect the keys, whose randomness comes from liboqs.
- `perf_counter_ns` is read before and after a single call to liboqs-python, so the time includes the overhead of the Python wrapper.
- Single thread, mains power, best-performance plan, no other load, as noted in the `run.json` of each session.
- Tables give medians and interquartile ranges. `summary.csv` adds 95 % bootstrap intervals of the median (10,000 resamples within each session) and the difference between the highest and lowest session median, as a percentage of the median.

**Reading differences.** Medians of the same variant moved by up to 10.5 % from one session to another, leaving aside Classic McEliece key generation without `f`. We therefore draw no conclusion from differences of about 10 % or less, even when the bootstrap intervals do not overlap.

## Sizes

In bytes. Classic McEliece variants with `f` have the same sizes as those without it. The integration tests check these sizes against the real keys and ciphertexts. All shared secrets have 32 bytes.

| Variant | Level | Public key | Secret key | Ciphertext | Public key + ciphertext |
|---|---:|---:|---:|---:|---:|
| HQC-1 | 1 | 2,241 | 32 | 4,433 | 6,674 |
| HQC-3 | 3 | 4,514 | 32 | 8,978 | 13,492 |
| HQC-5 | 5 | 7,237 | 32 | 14,421 | 21,658 |
| BIKE-L1 | 1 | 1,541 | 5,223 | 1,573 | 3,114 |
| BIKE-L3 | 3 | 3,083 | 10,105 | 3,115 | 6,198 |
| BIKE-L5 | 5 | 5,122 | 16,494 | 5,154 | 10,276 |
| Classic-McEliece-348864 | 1 | 261,120 | 6,492 | 96 | 261,216 |
| Classic-McEliece-460896 | 3 | 524,160 | 13,608 | 156 | 524,316 |
| Classic-McEliece-6688128 | 5 | 1,044,992 | 13,932 | 208 | 1,045,200 |
| Classic-McEliece-6960119 | 5 | 1,047,319 | 13,948 | 194 | 1,047,513 |
| Classic-McEliece-8192128 | 5 | 1,357,824 | 14,120 | 208 | 1,358,032 |
| ML-KEM-512 | 1 | 800 | 1,632 | 768 | 1,568 |
| ML-KEM-768 | 3 | 1,184 | 2,400 | 1,088 | 2,272 |
| ML-KEM-1024 | 5 | 1,568 | 3,168 | 1,568 | 3,136 |

![Public key, secret key and ciphertext sizes of each variant, on a logarithmic scale](sizes.png)

HQC secret keys have 32 bytes because only a seed is stored.

## Times

Median in microseconds, with the interquartile range in brackets.

| Variant | keygen | encaps | decaps |
|---|---:|---:|---:|
| HQC-1 | 28.1 (26.3–30.0) | 44.1 (40.6–45.6) | 104.2 (90.0–106.6) |
| HQC-3 | 52.8 (50.8–55.8) | 97.3 (88.1–98.6) | 208.7 (196.8–222.5) |
| HQC-5 | 99.7 (96.7–103.3) | 197.0 (178.5–203.1) | 403.3 (397.4–412.4) |
| BIKE-L1 | 133.6 (129.7–138.7) | 35.4 (34.4–36.6) | 442.6 (421.1–461.1) |
| BIKE-L3 | 359.1 (352.9–369.9) | 71.0 (69.9–73.1) | 1,311.0 (1,286.4–1,331.3) |
| BIKE-L5 | 889.3 (875.4–903.6) | 143.5 (141.6–145.0) | 3,669.5 (3,629.4–3,710.2) |
| Classic-McEliece-348864 | 26,685.6 (22,354.5–31,514.4) | 44.9 (39.2–55.0) | 135.1 (122.8–144.9) |
| Classic-McEliece-348864f | 22,019.2 (21,923.5–22,167.8) | 44.7 (39.4–53.4) | 135.1 (124.2–143.4) |
| Classic-McEliece-460896 | 76,494.9 (63,753.4–90,975.7) | 91.6 (81.0–104.9) | 152.8 (147.8–162.2) |
| Classic-McEliece-460896f | 62,890.2 (62,654.6–63,138.3) | 88.3 (77.6–101.1) | 152.0 (148.0–163.9) |
| Classic-McEliece-6688128 | 134,651.5 (97,886.0–175,038.1) | 167.4 (152.6–181.7) | 158.9 (156.9–163.0) |
| Classic-McEliece-6688128f | 96,100.6 (95,253.3–96,698.8) | 163.7 (148.5–178.6) | 159.3 (157.5–164.8) |
| Classic-McEliece-6960119 | 114,749.1 (88,452.3–142,992.4) | 167.1 (153.0–184.8) | 157.1 (153.7–169.7) |
| Classic-McEliece-6960119f | 88,729.9 (88,299.1–89,250.7) | 163.0 (147.7–182.8) | 156.8 (154.0–169.9) |
| Classic-McEliece-8192128 | 130,233.1 (101,329.1–161,590.0) | 199.7 (184.2–221.6) | 159.0 (157.4–164.6) |
| Classic-McEliece-8192128f | 102,070.2 (101,530.6–102,545.9) | 196.4 (180.4–218.9) | 158.5 (156.7–162.7) |
| ML-KEM-512 | 20.5 (17.1–23.2) | 12.9 (12.1–13.6) | 11.5 (10.6–11.8) |
| ML-KEM-768 | 25.7 (22.3–28.3) | 16.8 (15.2–17.6) | 16.6 (14.8–17.2) |
| ML-KEM-1024 | 28.9 (25.0–32.0) | 21.0 (18.9–21.8) | 22.1 (19.4–22.6) |

![Median time of each operation for each variant, on a logarithmic scale](times.png)

- At level 1, HQC and Classic McEliece encapsulate in the same time within the 10 % margin.
- From level 1 to level 5, decapsulation time grows about 4 times for HQC and 8 times for BIKE, but less than 20 % for Classic McEliece. HQC decapsulates faster than Classic McEliece at level 1 and slower at levels 3 and 5.

## Relative to ML-KEM

Median time divided by that of ML-KEM at the same claimed level. For Classic McEliece, the variant with the fastest key generation at each level.

| Level | Variant | keygen | encaps | decaps |
|---|---|---:|---:|---:|
| 1 | HQC-1 | 1.4 | 3.4 | 9.1 |
| 1 | BIKE-L1 | 6.5 | 2.7 | 38.6 |
| 1 | Classic-McEliece-348864f | 1,072.2 | 3.5 | 11.8 |
| 3 | HQC-3 | 2.1 | 5.8 | 12.6 |
| 3 | BIKE-L3 | 14.0 | 4.2 | 79.1 |
| 3 | Classic-McEliece-460896f | 2,446.1 | 5.3 | 9.2 |
| 5 | HQC-5 | 3.4 | 9.4 | 18.3 |
| 5 | BIKE-L5 | 30.7 | 6.8 | 166.1 |
| 5 | Classic-McEliece-6960119f | 3,066.7 | 7.8 | 7.1 |

The ML-KEM operations take 11 to 29 µs, so fixed costs such as the Python wrapper weigh most on them. The ratios between the native implementations are probably higher than these.

## Classic McEliece with and without `f`

Difference of each variant without `f` with respect to its `f` counterpart.

| Parameters | keygen, Q1 against `f` median | keygen median | encaps median | decaps median |
|---|---:|---:|---:|---:|
| 348864 | +1.5 % | +21.2 % | +0.5 % | +0.0 % |
| 460896 | +1.4 % | +21.6 % | +3.7 % | +0.6 % |
| 6688128 | +1.9 % | +40.1 % | +2.3 % | -0.3 % |
| 6960119 | -0.3 % | +29.3 % | +2.5 % | +0.2 % |
| 8192128 | -0.7 % | +27.6 % | +1.7 % | +0.3 % |

![Every Classic McEliece key generation, one dot per repetition: variants without f form steps, variants with f a single cluster](keygen_mceliece.png)

**Key generation.** Without `f`, a candidate key that cannot be brought to the required form is discarded and generation starts again. The first quartile, dominated by keys accepted at the first attempt, is within 2 % of the `f` median; the median is 21 to 40 % higher because of the retries. As the times form steps, that median can jump from one step to the next between sessions, and it describes the operation poorly: use the figure.

**A check on the noise.** In liboqs 0.17.0 the two variants of each pair share the code of encapsulation and decapsulation and differ only in key generation, so the last two columns should be zero. They reach 3.7 %, and for 6688128 the encapsulation intervals do not even overlap. The bootstrap intervals are thus too narrow to judge small differences.

## Variation between sessions

Largest difference between session medians within each family.

| Family | keygen | encaps | decaps |
|---|---:|---:|---:|
| hqc | 2.4 % | 3.2 % | 2.4 % |
| bike | 0.8 % | 1.1 % | 1.8 % |
| mceliece | 13.1 % | 10.5 % | 9.7 % |
| mlkem | 10.2 % | 3.3 % | 2.9 % |

## Decapsulation failures

There were no failures in 600 round-trips per variant. That only bounds the failure rate of each variant below about 0.5 % (3/600, 95 % confidence). The rates that HQC and BIKE are designed for are far too low to observe here. Classic McEliece has no decryption failures by design.

## Threats to validity

**Measurement**

- The CPU mixes performance and efficiency cores, and WSL2 does not let us control which one runs a measurement, nor its frequency.
- The cost of the Python wrapper is included. It was [quantified later](../../speed_kem/README.md), on another machine: a few microseconds for most operations, but for Classic McEliece encapsulation it more than doubles the time, as the public key is copied on every call. So the encapsulation times of Classic McEliece above, and their comparison with HQC at level 1, describe calls from Python and not liboqs itself: in C, on that machine, Classic McEliece encapsulated about 3 times as fast as HQC at level 1.
- Variants are interleaved, so each operation may start with caches filled by another variant. Key generation is the first call of each repetition and may be the most affected. A program that repeats one operation would probably see lower times.
- Three sessions on one machine are too few to estimate the variation between sessions, and the bootstrap intervals do not include it.

**Comparison**

- We compare implementations. On this CPU liboqs selects AVX2 code for the four families, but the effort put into optimising each one differs.
- The security claims are not equal: liboqs lists BIKE as IND-CPA and the other three as IND-CCA2.
- Levels are those claimed by the designers. For Classic McEliece they are under discussion: the [liboqs 0.17.0 release notes](https://github.com/open-quantum-safe/liboqs/releases/tag/0.17.0) cite recent cryptanalysis reports and a BSI recommendation among the reasons to disable it by default, and announce its removal in 0.18.0.
- Resistance to side channels was not evaluated.

**Generalisation**

- One CPU, one compiler and one version of each library. Other machines, and ARM64 in particular, may order the families differently, as the [ARM64 campaign](../arm64-2027-01-02/README.md) shows.
- Only the KEM operations were timed. In a protocol, the time to send a public key of up to 1.36 MB may outweigh all of them.
