"""The measurement engine against the real liboqs."""
from codebench import bench, kem, registry


def test_real_measurement():
    oqs = kem.load_oqs()
    variants = registry.select(["mlkem"], oqs)

    samples = list(bench.run(oqs, variants, bench.Config(iterations=2, warmup=1)))

    assert len(samples) == 2 * len(variants) * len(bench.OPERATIONS)
    assert all(s.ok and s.elapsed_ns > 0 for s in samples)
