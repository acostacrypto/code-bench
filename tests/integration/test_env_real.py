"""Environment metadata collected inside the development image."""
import json

from codebench import env, kem


def test_collect():
    data = env.collect(kem.load_oqs())

    assert data["liboqs"]["version"] == "0.17.0"
    assert len(data["liboqs"]["commit"]) == 40
    assert data["liboqs"]["build_options"]["OQS_DIST_BUILD"] == "1"
    assert data["liboqs"]["compiler"].startswith("gcc")
    assert data["liboqs_python"] == "0.17.0"
    assert data["openssl"].startswith("OpenSSL 3.")
    assert data["architecture"] and data["kernel"] and data["logical_cpus"] > 0
    assert "hostname" not in json.dumps(data)
