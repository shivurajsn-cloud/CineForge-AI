import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from runtime_compatibility_manager import EXPECTED, plan_recovery


class RuntimeStatusAPITests(unittest.TestCase):
    def test_runtime_status_modes(self):
        client = TestClient(app)
        for changes, expected in [
            ({"gpu_available": False, "torch": "2.14.1+cpu", "cuda": None}, "CPU_PREVIEW_ONLY"),
            ({}, "RECOVERY_PREFLIGHT_REQUIRED"),
            ({"cuda": "wrong"}, "INCOMPATIBLE_RUNTIME"),
            ({"probe_ok": False}, "RUNTIME_PROBE_REVIEW_REQUIRED"),
        ]:
            with self.subTest(status=expected):
                evidence = dict(EXPECTED, gpu_available=True, probe_ok=True)
                evidence.update(changes)
                plan = plan_recovery(evidence)
                with patch("runtime_status_api.plan_recovery", return_value=plan) as probe:
                    response = client.get("/api/runtime/status")
                probe.assert_called_once_with()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertEqual(response.json(), plan)
                self.assertEqual(plan["status"], expected)
                self.assertTrue(plan["read_only"])
                self.assertTrue(plan["mock_only"])
                self.assertFalse(plan["recovery_allowed"])
                self.assertFalse(plan["real_generation_enabled"])

    def test_mutating_methods_rejected(self):
        client = TestClient(app)
        with patch("runtime_status_api.plan_recovery") as probe:
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                self.assertEqual(client.request(method, "/api/runtime/status").status_code, 405)
            probe.assert_not_called()
