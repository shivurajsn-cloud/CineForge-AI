import unittest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from studio_recovery_launcher import guard, REVISION


class RuntimePreviewGuardTests(unittest.TestCase):
    def test_pinned_revision(self):
        self.assertEqual(REVISION, "5825264739c50670c41abe2d8206de11d595e8f6")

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
