import unittest
from types import SimpleNamespace
from unittest.mock import patch
import runtime_compatibility_manager as manager


class RuntimeCompatibilityTests(unittest.TestCase):
    def evidence(self, **changes):
        return dict(manager.EXPECTED, gpu_available=True,
                    probe_ok=True, **{}) | changes

    def test_cpu_fallback(self):
        result = manager.plan_recovery(self.evidence(
            torch="2.14.1+cpu", cuda=None, gpu_available=False))
        self.assertEqual(result["status"], "CPU_PREVIEW_ONLY")
        self.assertFalse(result["runtime_compatible"])

    def test_exact_gpu_is_planning_only(self):
        result = manager.plan_recovery(self.evidence())
        self.assertTrue(result["runtime_compatible"])
        self.assertEqual(result["status"], "RECOVERY_PREFLIGHT_REQUIRED")
        self.assertEqual(result["next_action"], "VERIFY_BACKUPS_AND_REQUEST_APPROVAL")

    def test_each_mismatch_blocks(self):
        for key in manager.EXPECTED:
            with self.subTest(key=key):
                result = manager.plan_recovery(self.evidence(**{key: "wrong"}))
                self.assertFalse(result["runtime_compatible"])
                self.assertEqual(result["status"], "INCOMPATIBLE_RUNTIME")

    def test_unknown_evidence_blocks(self):
        for evidence in ({}, [], self.evidence(probe_ok=False),
                         self.evidence(gpu_available=1)):
            result = manager.plan_recovery(evidence)
            self.assertEqual(result["status"], "RUNTIME_PROBE_REVIEW_REQUIRED")
            self.assertFalse(result["runtime_compatible"])

    def test_safety_flags_all_paths(self):
        for evidence in ({}, self.evidence(), self.evidence(gpu_available=False),
                         self.evidence(cuda=None)):
            result = manager.plan_recovery(evidence)
            self.assertTrue(result["read_only"])
            self.assertTrue(result["mock_only"])
            for key in ("recovery_allowed", "recovery_executed",
                        "real_generation_enabled", "services_started",
                        "automatic_startup_enabled", "automatic_restart_allowed",
                        "automatic_install_allowed", "automatic_download_allowed",
                        "overwrite_allowed"):
                self.assertIs(result[key], False)

    def test_detect_cpu(self):
        torch = SimpleNamespace(__version__="2.14.1+cpu",
            version=SimpleNamespace(cuda=None),
            cuda=SimpleNamespace(is_available=lambda: False))
        with patch.object(manager.importlib, "import_module", return_value=torch):
            result = manager.detect_runtime()
        self.assertTrue(result["probe_ok"])
        self.assertFalse(result["gpu_available"])
        self.assertIsNone(result["cuda"])

    def test_detect_failure(self):
        with patch.object(manager.importlib, "import_module", side_effect=ImportError):
            result = manager.plan_recovery()
        self.assertEqual(result["status"], "RUNTIME_PROBE_REVIEW_REQUIRED")
