import unittest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from studio_recovery_launcher import guard, REVISION


class RuntimePreviewGuardTests(unittest.TestCase):
    def test_pinned_revision(self):
        self.assertEqual(REVISION, "ee2b057bb199ab8a7153f867f454dc1b5c47ee10")

    def test_runtime_read_only(self):
        app = FastAPI()
        @app.get("/api/runtime/status")
        def status():
            return {"read_only": True}
        client = TestClient(guard(app))
        self.assertEqual(client.get("/api/runtime/status").json(), {"read_only": True})
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            response = client.request(method, "/api/runtime/status")
            self.assertEqual(response.status_code, 405)
            self.assertEqual(response.json()["status"], "PREVIEW_WRITE_LOCKED")
        self.assertEqual(client.get("/api/generate").status_code, 403)
        self.assertEqual(client.post("/api/generate").status_code, 405)

    def test_recovery_state_read_only(self):
        app = FastAPI()
        @app.get("/api/runtime/recovery-state")
        def state():
            return {"read_only": True, "real_generation_enabled": False}
        client = TestClient(guard(app))
        response = client.get("/api/runtime/recovery-state")
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()["real_generation_enabled"], False)
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            response = client.request(method, "/api/runtime/recovery-state")
            self.assertEqual(response.status_code, 405)
            self.assertEqual(response.json()["status"], "PREVIEW_WRITE_LOCKED")
        head = client.head("/api/runtime/recovery-state")
        self.assertEqual(head.status_code, 405)
        self.assertEqual(head.content, b"")
        self.assertEqual(client.get("/api/runtime/recovery-state/extra").status_code, 403)
