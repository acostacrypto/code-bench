"""Tests for the liboqs loading guard (NFR-02)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codebench import kem


class LoadOqsTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)

    def assert_refused(self, message):
        # Importing the wrapper without a usable liboqs would download it.
        with mock.patch.dict(sys.modules):
            sys.modules.pop("oqs", None)
            with self.assertRaisesRegex(kem.LiboqsError, message):
                kem.load_oqs()
            self.assertNotIn("oqs", sys.modules)

    def test_missing_library(self):
        with tempfile.TemporaryDirectory() as empty:
            os.environ["OQS_INSTALL_PATH"] = empty
            self.assert_refused("liboqs not found")

    def test_unloadable_library(self):
        with tempfile.TemporaryDirectory() as prefix:
            library = Path(prefix, "lib", "liboqs.so")
            library.parent.mkdir()
            library.write_bytes(b"not a shared object")
            os.environ["OQS_INSTALL_PATH"] = prefix
            self.assert_refused("cannot load")

    def test_wrong_version(self):
        with mock.patch.object(kem, "LIBOQS_VERSION", "0.0.0"):
            self.assert_refused("expected liboqs 0.0.0")

    def test_loads_pinned_version(self):
        oqs = kem.load_oqs()
        self.assertEqual(oqs.oqs_version(), "0.17.0")
        self.assertEqual(oqs.oqs_python_version(), "0.17.0")


if __name__ == "__main__":
    unittest.main()
