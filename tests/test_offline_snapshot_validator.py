import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "snapshot_validator", Path(__file__).resolve().parents[1] / "scripts/verify_offline_recovery.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for i in range(20):
            (self.root / f"module_{i}.py").write_text("value = 1\n")
        for i in range(9):
            (self.root / f"data_{i}.json").write_text("{}")
        config = dict(mock_only=True, automatic_startup_enabled=False,
                      automatic_restart_allowed=False, automatic_download_allowed=False,
                      automatic_install_allowed=False, real_generation_enabled=False)
        (self.root / "service_config.json").write_text(json.dumps(config))
        self.entries = []
        for path in sorted(self.root.glob("*.py"))[:15]:
            raw = path.read_bytes()
            self.entries.append(dict(file=path.name, size_bytes=len(raw),
                                     sha256=hashlib.sha256(raw).hexdigest()))
        self.pin_manifest()

    def pin_manifest(self):
        raw = json.dumps(self.entries).encode()
        (self.root / "manifest_v6.json").write_bytes(raw)
        validator.MANIFEST_SHA = hashlib.sha256(raw).hexdigest()

    def test_valid(self):
        self.assertEqual(validator.validate(self.root)["manifest_entries_verified"], 15)

    def test_tampered_manifest(self):
        (self.root / "manifest_v6.json").write_text("[]")
        with self.assertRaisesRegex(ValueError, "checksum"):
            validator.validate(self.root)

    def test_tampered_file(self):
        (self.root / self.entries[0]["file"]).write_text("value = 2\n")
        with self.assertRaisesRegex(ValueError, "Integrity"):
            validator.validate(self.root)

    def test_missing_file(self):
        (self.root / self.entries[0]["file"]).unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            validator.validate(self.root)

    def test_path_traversal(self):
        self.entries[0]["file"] = "../outside.py"
        self.pin_manifest()
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            validator.validate(self.root)

    def test_duplicate(self):
        self.entries[1] = self.entries[0].copy()
        self.pin_manifest()
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            validator.validate(self.root)

    def test_generation_lock(self):
        path = self.root / "service_config.json"
        config = json.loads(path.read_text())
        config["real_generation_enabled"] = True
        path.write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, "Unsafe configuration"):
            validator.validate(self.root)

    def test_syntax_error(self):
        (self.root / "module_9.py").write_text("def broken(")
        with self.assertRaises(SyntaxError):
            validator.validate(self.root)

    def test_incomplete_snapshot(self):
        (self.root / "data_0.json").unlink()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            validator.validate(self.root)

if __name__ == "__main__":
    unittest.main()
