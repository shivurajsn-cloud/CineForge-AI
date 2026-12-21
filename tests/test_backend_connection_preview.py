import os
import unittest
from unittest.mock import patch
from urllib.error import URLError
from fastapi.testclient import TestClient
from backend_connection_preview import app


class PreviewIntegrationTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_panel_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertIn('fetch("/api/backend/status"', response.text)
        self.assertIn("Generation locked", response.text)

    def test_full_status_chain(self):
        for value, expected in ((True, "IDENTITY_VERIFICATION_REQUIRED"),
                                (False, "ENGINE_RESPONSE_REVIEW_REQUIRED")):
            with self.subTest(value=value), patch("backend_connection_manager._probe", return_value=value):
                response = self.client.get("/api/backend/status")
                self.assertEqual(response.status_code, 200)
                result = response.json()
                self.assertEqual(result["status"], expected)
                self.assertFalse(result["connection_applied"])
                self.assertFalse(result["real_generation_enabled"])
                self.assertFalse(result["recovery_executed"])
        self.assertNotIn("COMFYUI_URL", os.environ)

    def test_offline_chain(self):
        with patch("backend_connection_manager._probe", side_effect=URLError("offline")):
            result = self.client.get("/api/backend/status").json()
        self.assertEqual(result["status"], "RECOVERY_PREFLIGHT_REQUIRED")
        self.assertFalse(result["services_started"])

    def test_unsafe_config_chain(self):
        with patch.dict(os.environ, {"COMFYUI_URL": "https://example.com"}):
            with patch("backend_connection_manager._probe") as probe:
                result = self.client.get("/api/backend/status").json()
            probe.assert_not_called()
            self.assertEqual(result["status"], "MANUAL_REVIEW_REQUIRED")
            self.assertEqual(os.environ["COMFYUI_URL"], "https://example.com")

    def test_only_read_only_routes(self):
        schema = app.openapi()
        self.assertEqual(set(schema["paths"]), {"/", "/api/backend/status"})
        for path in schema["paths"]:
            self.assertEqual(set(schema["paths"][path]), {"get"})
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                with self.subTest(path=path, method=method):
                    self.assertEqual(self.client.request(method, path).status_code, 405)
        for path in ("/api/generate", "/api/gpu/release", "/api/recovery",
                     "/docs", "/openapi.json", "/redoc"):
            for method in ("GET", "POST"):
                self.assertEqual(self.client.request(method, path).status_code, 404)
