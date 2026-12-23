import unittest
from unittest.mock import patch
from automatic_recovery_planner import build_recovery_plan, discover_recovery_plan, ARCHIVES, LOCKS
from runtime_compatibility_manager import EXPECTED, plan_recovery
from backend_recovery_bridge import recovery_bridge_plan


class RecoveryPlannerTests(unittest.TestCase):
    def runtime(self, **changes):
        evidence = dict(EXPECTED, gpu_available=True, probe_ok=True)
        evidence.update(changes)
        return plan_recovery(evidence)

    def backend(self, status="UNREACHABLE"):
        with patch("backend_recovery_bridge.connection_plan", return_value={"status": status}):
            return recovery_bridge_plan()

    def test_cpu_preview(self):
        result = build_recovery_plan(self.runtime(gpu_available=False), self.backend())
        self.assertEqual(result["status"], "CPU_PREVIEW_ONLY")

    def test_existing_candidate_precedes_recovery(self):
        result = build_recovery_plan(self.runtime(), self.backend("LOCAL_ENGINE_CANDIDATE"))
        self.assertEqual(result["status"], "EXISTING_ENGINE_REVIEW_REQUIRED")

    def test_incompatible_runtime(self):
        result = build_recovery_plan(self.runtime(cuda="wrong"), self.backend())
        self.assertEqual(result["status"], "RUNTIME_REVIEW_REQUIRED")

    def test_backup_evidence_required(self):
        for checks in (None, {}, dict.fromkeys(ARCHIVES, 1), {"source": True}):
            result = build_recovery_plan(self.runtime(), self.backend(), checks)
            self.assertEqual(result["status"], "BACKUP_VERIFICATION_REQUIRED")

    def test_complete_evidence_never_authorizes_recovery(self):
        result = build_recovery_plan(self.runtime(), self.backend(), dict.fromkeys(ARCHIVES, True))
        self.assertEqual(result["status"], "RECOVERY_APPROVAL_REVIEW_REQUIRED")
        for key in LOCKS + ("recovery_allowed", "approval_granted", "live_backup_verified", "connection_applied"):
            self.assertIs(result[key], False)

    def test_unsafe_or_missing_report(self):
        for runtime in (None, {}, dict(self.runtime(), recovery_allowed=True),
                        dict(self.runtime(), checks={})):
            result = build_recovery_plan(runtime, self.backend())
            self.assertEqual(result["status"], "MANUAL_REVIEW_REQUIRED")
            self.assertFalse(result["recovery_allowed"])

    def test_discovery_never_reuses_old_backup_evidence(self):
        with patch("automatic_recovery_planner.plan_recovery", return_value=self.runtime()), patch("automatic_recovery_planner.recovery_bridge_plan", return_value=self.backend()):
            result = discover_recovery_plan()
        self.assertEqual(result["status"], "BACKUP_VERIFICATION_REQUIRED")

    def test_discovery_failure(self):
        with patch("automatic_recovery_planner.plan_recovery", side_effect=RuntimeError):
            result = discover_recovery_plan()
        self.assertEqual(result["status"], "MANUAL_REVIEW_REQUIRED")
