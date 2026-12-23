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
