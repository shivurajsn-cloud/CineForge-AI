import unittest
from unittest.mock import patch
import studio_startup_plan as startup


class StudioStartupPlanTests(unittest.TestCase):
    def test_unapproved_never_launches(self):
        with patch.object(startup, "discover_recovery_plan", return_value={"status": "CPU_PREVIEW_ONLY"}), patch.object(startup, "recover") as recover:
            for approval in (False, None, 1, "yes"):
                result = startup.startup(approval, "/local/source")
                self.assertEqual(result["status"], "APPROVAL_REQUIRED")
            recover.assert_not_called()

    def test_no_source_never_downloads(self):
        with patch.object(startup, "discover_recovery_plan", return_value={}), patch.object(startup, "recover") as recover:
            self.assertEqual(startup.startup(True)["status"], "LOCAL_SOURCE_REQUIRED")
            recover.assert_not_called()

    def test_approved_local_preview(self):
        preview = dict(status="PREVIEW_READY", preview_ready=True,
                       real_generation_enabled=False, engine_started=False,
                       automatic_install_allowed=False, automatic_download_allowed=False,
                       overwrite_allowed=False, restart_allowed=False)
        with patch.object(startup, "discover_recovery_plan", return_value={"status": "CPU_PREVIEW_ONLY"}), patch.object(startup, "recover", return_value=preview) as recover:
            result = startup.startup(True, "/local/source")
            recover.assert_called_once_with(approved=True, source="/local/source")
            self.assertTrue(result["preview_ready"])
            self.assertFalse(result["real_generation_enabled"])
            self.assertEqual(result["recovery_plan"]["status"], "CPU_PREVIEW_ONLY")

    def test_unsafe_response_rejected(self):
        with patch.object(startup, "discover_recovery_plan", return_value={}), patch.object(startup, "recover", return_value={"preview_ready": True, "real_generation_enabled": True}):
            self.assertFalse(startup.startup(True, "/local/source")["preview_ready"])

    def test_launcher_failure(self):
        with patch.object(startup, "discover_recovery_plan", return_value={}), patch.object(startup, "recover", side_effect=RuntimeError):
            self.assertEqual(startup.startup(True, "/local/source")["status"], "PREVIEW_REVIEW_REQUIRED")
