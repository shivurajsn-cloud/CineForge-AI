import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app


class ProductionBackendStatusTests(unittest.TestCase):
    def test_status_integration(self):
        with TestClient(app) as client:
            with patch("backend_recovery_bridge.connection_plan",
                       return_value={"status": "UNREACHABLE"}):
                response = client.get("/api/backend/status")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["cache-control"], "no-store")
            result = response.json()
            self.assertEqual(result["status"], "RECOVERY_PREFLIGHT_REQUIRED")
            self.assertIs(result["read_only"], True)
            for key in ("connection_applied", "recovery_executed",
                        "services_started", "real_generation_enabled"):
                self.assertIs(result[key], False)
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                self.assertEqual(client.request(method, "/api/backend/status").status_code, 405)

    def test_studio_and_existing_routes(self):
        with TestClient(app) as client:
            response = client.get("/studio")
            self.assertEqual(response.status_code, 200)
            self.assertIn('id="backend-discovery-status"', response.text)
            self.assertIn("checkBackendDiscovery();", response.text)
            self.assertIn('id="generate"', response.text)
            self.assertIn('id="reference-upload"', response.text)
            self.assertIn('id="wan22-refresh"', response.text)
            self.assertIn('id="credit-refresh"', response.text)
        paths = app.openapi()["paths"]
        self.assertEqual(set(paths["/api/backend/status"]), {"get"})
        self.assertIn("post", paths["/api/generate"])
        self.assertIn("post", paths["/api/gpu/fallback"])
