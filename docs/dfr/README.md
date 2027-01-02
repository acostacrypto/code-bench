# Decryption failures

A failure is a round-trip whose two shared secrets differ. Each trial used a new key. **No failure was seen, which does not mean that the rate is zero**: it means that it is below the bound of the last column, with 95 % confidence.

| Scheme | Trials | Failures | Failure rate below |
|---|---:|---:|---:|
| BIKE-L1 | 1,000,000 | 0 | 3.00e-06 |
| BIKE-L3 | 300,000 | 0 | 9.99e-06 |
| BIKE-L5 | 100,000 | 0 | 3.00e-05 |
| Toy McEliece, m = 4, t = 2 | 100,000 | 0 | 3.00e-05 |

As a control of the toy experiment, with 3 errors instead of 2 all 100,000 trials failed.

## What this says

- The bound is about `3/N` for `N` trials without failures. The rates that BIKE is designed for are far below anything that an experiment like this can reach, so it neither supports nor questions them.
- The toy McEliece cannot fail with at most `t` errors: Patterson's decoder corrects them all. The experiment checks the implementation, not a probability.
- Classic McEliece has no decryption failures by design. HQC and ML-KEM were not measured here.

## Method

- liboqs 0.17.0, commit `53cad902c0e2b9104de2497c0cf2c86d1f6a2b83`, x86_64, on 2027-01-02.
- `analysis/dfr.py` counts the BIKE failures, and `python -m educational.dfr --trials 100000` those of the toy. See the [README](../../README.md#decryption-failure-rate).
