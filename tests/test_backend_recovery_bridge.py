import unittest
from unittest.mock import patch
from backend_recovery_bridge import recovery_bridge_plan


class RecoveryBridgeTests(unittest.TestCase):
    def test_routes_and_locks(self):
        cases = {
            "LOCAL_ENGINE_CANDIDATE": ("IDENTITY_VERIFICATION_REQUIRED", "VERIFY_EXISTING_ENGINE"),
            "UNREACHABLE": ("RECOVERY_PREFLIGHT_REQUIRED", "REVIEW_OFFLINE_RECOVERY_PLAN"),
            "INVALID_RESPONSE": ("ENGINE_RESPONSE_REVIEW_REQUIRED", "REVIEW_LOCAL_SERVICE"),
            "MANUAL_CONFIGURATION_REVIEW_REQUIRED": ("MANUAL_REVIEW_REQUIRED", "REVIEW_CONFIGURATION"),
            "UNKNOWN": ("MANUAL_REVIEW_REQUIRED", "REVIEW_CONFIGURATION"),
            None: ("MANUAL_REVIEW_REQUIRED", "REVIEW_CONFIGURATION"),
        }
        for status, expected in cases.items():
            with self.subTest(status=status):
                with patch("backend_recovery_bridge.connection_plan",
                           return_value={"status": status, "real_generation_enabled": True,
                                         "identity_verified": True, "app_ready": True}) as probe:
                    result = recovery_bridge_plan()
                probe.assert_called_once_with()
                self.assertEqual((result["status"], result["next_action"]), expected)
                self.assertEqual(result["discovery_status"], status)
                for key in ("app_ready", "identity_verified", "recovery_executed",
                            "connection_applied", "services_started", "automatic_startup_enabled",
                            "automatic_restart_allowed", "automatic_install_allowed",
                            "automatic_download_allowed", "overwrite_allowed", "real_generation_enabled"):
                    self.assertIs(result[key], False, key)
                self.assertIs(result["read_only"], True)
                self.assertIs(result["mock_only"], True)
