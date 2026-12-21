import os
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import URLError
import backend_connection_manager as manager


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def assert_locked(self, result):
        for key in ("connection_applied", "identity_verified",
                    "real_generation_enabled", "automatic_startup_enabled",
                    "automatic_restart_allowed", "automatic_install_allowed",
                    "automatic_download_allowed"):
            self.assertIs(result[key], False, key)
        self.assertIs(result["read_only"], True)
        self.assertIs(result["mock_only"], True)

    def test_online_candidate(self):
        with patch.object(manager, "_probe", return_value=True):
            result = manager.connection_plan()
        self.assertEqual(result["status"], "LOCAL_ENGINE_CANDIDATE")
        self.assertEqual(result["candidate_url"], manager.LOCAL_ENGINE)
        self.assertTrue(result["engine_detected"])
        self.assertNotIn("COMFYUI_URL", os.environ)
        self.assert_locked(result)

    def test_offline(self):
        with patch.object(manager, "_probe", side_effect=URLError("offline")):
            result = manager.connection_plan()
        self.assertEqual(result["status"], "UNREACHABLE")
        self.assert_locked(result)

    def test_invalid_response(self):
        with patch.object(manager, "_probe", return_value=False):
            result = manager.connection_plan()
        self.assertEqual(result["status"], "INVALID_RESPONSE")
        self.assert_locked(result)

    def test_invalid_json(self):
        with patch.object(manager, "_probe", side_effect=ValueError("invalid")):
            result = manager.connection_plan()
        self.assertEqual(result["status"], "INVALID_RESPONSE")
        self.assert_locked(result)

    def test_external_configuration_blocked(self):
        for url in ("https://example.com", "http://localhost:8188",
                    "http://127.0.0.1:9999", "http://127.0.0.1:8188/path"):
            with self.subTest(url=url), patch.dict(os.environ, {"COMFYUI_URL": url}):
                with patch.object(manager, "_probe") as probe:
                    result = manager.connection_plan()
                probe.assert_not_called()
                self.assertEqual(result["status"], "MANUAL_CONFIGURATION_REVIEW_REQUIRED")
                self.assertEqual(os.environ["COMFYUI_URL"], url)
                self.assert_locked(result)

    def test_configured_local(self):
        url = manager.LOCAL_ENGINE + "/"
        with patch.dict(os.environ, {"COMFYUI_URL": url}):
            with patch.object(manager, "_probe", return_value=True):
                result = manager.connection_plan()
            self.assertEqual(os.environ["COMFYUI_URL"], url)
        self.assertEqual(result["status"], "LOCAL_ENGINE_CANDIDATE")
        self.assert_locked(result)

    def test_probe_http_contract(self):
        with patch.object(manager, "build_opener") as build:
            response = build.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'{"system": {}, "devices": []}'
            self.assertTrue(manager._probe())
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, manager.LOCAL_ENGINE + "/system_stats")
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 3)
            self.assertEqual(build.call_args.args[0].proxies, {})
            self.assertIsInstance(build.call_args.args[1], manager._NoRedirect)

    def test_redirect_denied(self):
        self.assertIsNone(manager._NoRedirect().redirect_request(
            None, None, 302, "", {}, "https://example.com"))

    def test_probe_rejects_invalid_shapes(self):
        for body in (b'[]', b'{}', b'{"system": [], "devices": []}',
                     b'{"system": {}, "devices": {}}'):
            with self.subTest(body=body), patch.object(manager, "build_opener") as build:
                response = build.return_value.open.return_value.__enter__.return_value
                response.status = 200
                response.read.return_value = body
                self.assertFalse(manager._probe())

    def test_oversized_response(self):
        with patch.object(manager, "build_opener") as build:
            response = build.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b"x" * (manager.MAX_RESPONSE_BYTES + 1)
            self.assertFalse(manager._probe())
            response.read.assert_called_once_with(manager.MAX_RESPONSE_BYTES + 1)

    def test_non_200_response(self):
        with patch.object(manager, "build_opener") as build:
            response = build.return_value.open.return_value.__enter__.return_value
            response.status = 204
            self.assertFalse(manager._probe())
            response.read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
