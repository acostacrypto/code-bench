# What Python adds to liboqs

`codebench` times liboqs through `liboqs-python`. This compares that with `speed_kem`, liboqs' own benchmark in C, on the same library and machine.

- **Classic McEliece encapsulation takes 2 to 3.5 times as long from Python.** The wrapper copies the public key, 261 kB to 1.36 MB, on every call.
- For ML-KEM, whose operations take microseconds, Python adds 2 to 3.5 µs, which is 14 to 45 %.
- For HQC and BIKE it adds at most 13 %, and under 3 % to their level 5 encapsulation.

## Method

- Both repeat one operation for 3 s and average it. Encapsulation reuses one public key and decapsulation one ciphertext.
- Three rounds, alternating which of the two runs first. Values are medians over the rounds, and each difference is taken within its round.
- Intel Xeon at 2.10 GHz, 4 virtual CPUs of a cloud machine, x86_64. **Not the reference laptop**: the absolute times are not comparable with those of the [campaign](../campaigns/v0.1.0/README.md).
- liboqs 0.17.0, commit `53cad902c0e2b9104de2497c0cf2c86d1f6a2b83`, measured on 2027-01-02.

The data are in [`overhead.csv`](overhead.csv), with the lowest and highest round of each difference. To repeat it, see the [README](../../README.md#overhead-of-python).

## Classic McEliece encapsulation

Times in microseconds.

| Variant | Public key (bytes) | C | Python | Difference |
|---|---:|---:|---:|---:|
| Classic-McEliece-348864 | 261,120 | 14.3 | 28.7 | +14.6 |
| Classic-McEliece-348864f | 261,120 | 14.4 | 29.3 | +14.9 |
| Classic-McEliece-460896 | 524,160 | 28.7 | 57.4 | +28.7 |
| Classic-McEliece-460896f | 524,160 | 28.1 | 55.1 | +27.0 |
| Classic-McEliece-6688128 | 1,044,992 | 46.0 | 122.3 | +75.1 |
| Classic-McEliece-6688128f | 1,044,992 | 43.8 | 124.0 | +72.4 |
| Classic-McEliece-6960119 | 1,047,319 | 47.2 | 126.1 | +78.6 |
| Classic-McEliece-6960119f | 1,047,319 | 48.1 | 130.4 | +82.4 |
| Classic-McEliece-8192128 | 1,357,824 | 50.7 | 175.9 | +124.7 |
| Classic-McEliece-8192128f | 1,357,824 | 49.7 | 169.7 | +120.0 |

## All operations

Time in C in microseconds and, in brackets, what Python adds.

| Variant | keygen | encaps | decaps |
|---|---:|---:|---:|
| HQC-1 | 22.0 (+11.8 %) | 43.9 (+8.1 %) | 107.5 (+1.1 %) |
| HQC-3 | 54.0 (+5.4 %) | 104.8 (+3.4 %) | 243.2 (+0.8 %) |
| HQC-5 | 113.1 (+2.8 %) | 220.5 (+2.4 %) | 500.8 (+1.4 %) |
| BIKE-L1 | 167.4 (+3.4 %) | 29.7 (+12.3 %) | 447.4 (+1.6 %) |
| BIKE-L3 | 489.9 (+1.1 %) | 66.3 (+6.3 %) | 1,376.4 (+0.0 %) |
| BIKE-L5 | 1,250.0 (-0.8 %) | 137.6 (+2.2 %) | 3,457.1 (+0.3 %) |
| Classic-McEliece-348864 | 40,031.7 (+2.1 %) | 14.3 (+102.2 %) | 154.9 (+3.0 %) |
| Classic-McEliece-348864f | 30,238.4 (+1.3 %) | 14.4 (+105.7 %) | 151.9 (+3.2 %) |
| Classic-McEliece-460896 | 111,886.1 (+17.6 %) | 28.7 (+99.6 %) | 196.6 (+4.2 %) |
| Classic-McEliece-460896f | 86,914.6 (+0.0 %) | 28.1 (+96.3 %) | 193.2 (+2.7 %) |
| Classic-McEliece-6688128 | 222,181.2 (-10.5 %) | 46.0 (+163.1 %) | 206.6 (+2.6 %) |
| Classic-McEliece-6688128f | 133,184.6 (+1.0 %) | 43.8 (+164.9 %) | 206.9 (+1.8 %) |
| Classic-McEliece-6960119 | 159,991.7 (-1.3 %) | 47.2 (+166.7 %) | 200.4 (+2.7 %) |
| Classic-McEliece-6960119f | 122,994.4 (+0.4 %) | 48.1 (+171.3 %) | 201.4 (+2.8 %) |
| Classic-McEliece-8192128 | 179,592.9 (+0.6 %) | 50.7 (+245.8 %) | 205.4 (+2.1 %) |
| Classic-McEliece-8192128f | 143,220.6 (-0.4 %) | 49.7 (+241.4 %) | 203.7 (+3.1 %) |
| ML-KEM-512 | 5.6 (+35.3 %) | 6.4 (+44.7 %) | 7.3 (+26.9 %) |
| ML-KEM-768 | 8.7 (+27.2 %) | 9.4 (+36.9 %) | 11.4 (+17.6 %) |
| ML-KEM-1024 | 11.9 (+27.1 %) | 12.8 (+22.2 %) | 15.3 (+13.8 %) |

## Limits

- Small differences, of either sign, are noise. Classic McEliece key generation without `f` is the extreme case: its random retries leave few repetitions in 3 s, and its difference ranged from -38 % to +21 % between rounds. Nothing follows from it.
- Both loops repeat one operation with warm caches. `codebench` interleaves the variants, so its times differ from these for other reasons too.
- One machine. How much a copy costs depends on its memory.
