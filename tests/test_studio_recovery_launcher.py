import unittest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
import studio_recovery_launcher as launcher


class RecoveryLauncherTests(unittest.TestCase):
    def test_approval(self):
        with patch.object(launcher, "port_free") as port:
            for approval in (False, None, 1, "yes"):
                result = launcher.recover(approval)
                self.assertEqual(result["status"], "APPROVAL_REQUIRED")
                self.assertFalse(result["real_generation_enabled"])
            port.assert_not_called()

    def test_missing_dependency(self):
        with patch.object(launcher.importlib.util, "find_spec", return_value=None), patch.object(launcher.subprocess, "Popen") as start:
            self.assertEqual(launcher.recover(True)["status"], "DEPENDENCIES_MISSING")
            start.assert_not_called()

    def test_port_conflict(self):
        with patch.object(launcher.importlib.util, "find_spec", return_value=True), patch.object(launcher, "port_free", return_value=False), patch.object(launcher, "git") as git, patch.object(launcher, "inspect_existing", return_value=[]):
            self.assertEqual(launcher.recover(True)["status"], "PORT_OCCUPIED_REVIEW_REQUIRED")
            git.assert_not_called()

    def test_bad_source(self):
        with patch.object(launcher.importlib.util, "find_spec", return_value=True), patch.object(launcher, "port_free", return_value=True), patch.object(launcher, "verify_source", return_value=False), patch.object(launcher.subprocess, "Popen") as start:
            self.assertEqual(launcher.recover(True, ".")["status"], "SOURCE_VERIFICATION_FAILED")
            start.assert_not_called()

    def test_guard(self):
        app = FastAPI()
        @app.get("/studio")
        def studio():
            return {"ok": True}
        with TestClient(launcher.guard(app)) as client:
            self.assertEqual(client.get("/studio").status_code, 200)
            self.assertEqual(client.get("/docs").status_code, 403)
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                for path in ("/api/generate", "/api/gpu/fallback", "/api/backend/status", "/api/reference-images"):
                    self.assertEqual(client.request(method, path).status_code, 405)

    def test_legacy_connections(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        legacy = Mock(return_value=[])
        self.assertEqual(launcher.process_listeners(SimpleNamespace(connections=legacy)), [])
        legacy.assert_called_once_with(kind="tcp")

    def test_modern_connections(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        modern = Mock(return_value=[])
        legacy = Mock()
        launcher.process_listeners(SimpleNamespace(net_connections=modern, connections=legacy))
        modern.assert_called_once_with(kind="tcp")
        legacy.assert_not_called()

    def test_missing_connection_api(self):
        with self.assertRaisesRegex(RuntimeError, "PROCESS_CONNECTION_API_UNAVAILABLE"):
            launcher.process_listeners(object())

    def test_unexpected_error_is_json(self):
        import json
        with patch.object(launcher.importlib.util, "find_spec", side_effect=AttributeError("legacy")):
            result = launcher.recover(True)
        self.assertEqual(result["status"], "RECOVERY_REVIEW_REQUIRED")
        self.assertFalse(result["preview_ready"])
        self.assertIn("AttributeError", json.dumps(result))

    def test_listener_identity(self):
        from types import SimpleNamespace as S
        from unittest.mock import Mock
        for ip, port, expected in (("127.0.0.1", 7864, True), ("0.0.0.0", 7864, False), ("127.0.0.1", 7863, False)):
            process = S(connections=Mock(return_value=[S(status="LISTEN", laddr=S(ip=ip, port=port))]))
            self.assertEqual(launcher.owns_listener(process), expected)

    def test_verified_existing_reused_without_start(self):
        evidence = [{"pid": 123}]
        verified = dict(status="PREVIEW_READY", preview_ready=True, service_reused=True, pid=123)
        with patch.object(launcher.importlib.util, "find_spec", return_value=True), patch.object(launcher, "port_free", return_value=False), patch.object(launcher, "inspect_existing", return_value=evidence), patch.object(launcher, "verify_existing", return_value=verified), patch.object(launcher.subprocess, "Popen") as start, patch.object(launcher, "git") as git:
            result = launcher.recover(True)
            self.assertTrue(result["service_reused"])
            self.assertFalse(result["real_generation_enabled"])
            start.assert_not_called()
            git.assert_not_called()

    def test_existing_verification_exception_blocks(self):
        with patch.object(launcher, "inspect_existing", return_value=[{"pid": 123}]), patch.object(launcher, "verify_existing", side_effect=RuntimeError("unknown")):
            result = launcher.existing_result({"preview_ready": False})
        self.assertEqual(result["status"], "PORT_OCCUPIED_REVIEW_REQUIRED")
        self.assertFalse(result["preview_ready"])

    def test_multiple_listeners_rejected(self):
        import sys
        from types import SimpleNamespace
        with patch.dict(sys.modules, {"psutil": SimpleNamespace()}):
            self.assertIsNone(launcher.verify_existing([]))
            self.assertIsNone(launcher.verify_existing([{}, {}]))

    def test_existing_identity_mismatch(self):
        from unittest.mock import Mock
        process = Mock()
        process.create_time.return_value = 2
        process.cwd.return_value = '/tmp/cineforge_test'
        process.cmdline.return_value = []
        import sys
        from types import SimpleNamespace
        with patch.dict(sys.modules, {"psutil": SimpleNamespace(Process=Mock(return_value=process))}):
            self.assertIsNone(launcher.verify_existing([{"pid": 123, "created": 1}]))

    def test_http_unsafe_flags_rejected(self):
        import json
        from unittest.mock import MagicMock
        opener = MagicMock()
        opener.open.return_value.__enter__.return_value.read.return_value = json.dumps({"read_only": True, "mock_only": True, "real_generation_enabled": False}).encode()
        with patch.object(launcher.urllib.request, "build_opener", return_value=opener):
            self.assertFalse(launcher.verify_preview_http())

    def test_git_blob_hash_known_vectors(self):
        self.assertEqual(launcher.git_blob_hash(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(launcher.git_blob_hash(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")
        self.assertNotEqual(launcher.git_blob_hash(b"hello\n"), launcher.git_blob_hash(b"hello!\n"))

    def test_untrusted_launcher_blob_rejected(self):
        import sys
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "studio_recovery_launcher.py").write_bytes(b"untrusted")
            process = Mock()
            process.create_time.return_value = 1
            process.cwd.return_value = directory
            process.exe.return_value = sys.executable
            process.cmdline.return_value = [sys.executable, "-B", "-c", launcher.launch_code(root)]
            with patch.dict(sys.modules, {"psutil": SimpleNamespace(Process=Mock(return_value=process))}), patch.object(launcher, "owns_listener", return_value=True), patch.object(launcher, "verify_source", return_value=True), patch.object(launcher, "verify_preview_http") as http:
                self.assertIsNone(launcher.verify_existing([{"pid": 123, "created": 1}]))
                http.assert_not_called()
