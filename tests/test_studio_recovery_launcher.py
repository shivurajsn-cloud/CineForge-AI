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
        with patch.object(launcher.importlib.util, "find_spec", return_value=True), patch.object(launcher, "port_free", return_value=False), patch.object(launcher, "git") as git:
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
