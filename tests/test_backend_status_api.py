import unittest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend_status_api import router


class BackendStatusApiTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_status_routes(self):
        cases = {
            "LOCAL_ENGINE_CANDIDATE": "IDENTITY_VERIFICATION_REQUIRED",
            "UNREACHABLE": "RECOVERY_PREFLIGHT_REQUIRED",
            "INVALID_RESPONSE": "ENGINE_RESPONSE_REVIEW_REQUIRED",
            "MANUAL_CONFIGURATION_REVIEW_REQUIRED": "MANUAL_REVIEW_REQUIRED",
            "UNKNOWN": "MANUAL_REVIEW_REQUIRED",
        }
        for discovery, expected in cases.items():
            with self.subTest(discovery=discovery):
                with patch("backend_recovery_bridge.connection_plan",
                           return_value={"status": discovery}):
                    response = self.client.get("/api/backend/status")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["cache-control"], "no-store")
                result = response.json()
                self.assertEqual(result["status"], expected)
                self.assertIs(result["read_only"], True)
                self.assertIs(result["mock_only"], True)
                for key in ("app_ready", "identity_verified", "connection_applied",
                            "recovery_executed", "services_started", "overwrite_allowed",
                            "automatic_startup_enabled", "automatic_restart_allowed",
                            "automatic_download_allowed", "automatic_install_allowed",
                            "real_generation_enabled"):
                    self.assertIs(result[key], False, key)

    def test_mutating_methods_denied(self):
        with patch("backend_status_api.recovery_bridge_plan") as plan:
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                with self.subTest(method=method):
                    response = self.client.request(method, "/api/backend/status")
                    self.assertEqual(response.status_code, 405)
            plan.assert_not_called()
