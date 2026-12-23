from pathlib import Path
import unittest


class StudioRuntimePanelTests(unittest.TestCase):
    def test_panel_wiring_and_read_only_contract(self):
        html = (Path(__file__).resolve().parents[1] / "studio.html").read_text()
        for element in ("runtime-heading", "runtime-status", "runtime-details", "runtime-refresh"):
            self.assertEqual(html.count('id="' + element + '"'), 1)
        script = html.split("let runtimeBusy=false;", 1)[1].split("let wan22Checking=false;", 1)[0]
        self.assertEqual(script.count("fetch("), 1)
        self.assertIn("fetch('/api/runtime/status',{method:'GET',cache:'no-store',redirect:'error'", script)
        self.assertIn("credentials:'same-origin'", script)
        self.assertIn("locks.every(k=>r[k]===false)", script)
        self.assertIn("r.read_only!==true||r.mock_only!==true", script)
        for status in ("CPU_PREVIEW_ONLY", "INCOMPATIBLE_RUNTIME", "RUNTIME_PROBE_REVIEW_REQUIRED", "RECOVERY_PREFLIGHT_REQUIRED"):
            self.assertIn(status, script)
        for flag in ("recovery_allowed", "real_generation_enabled", "automatic_install_allowed", "automatic_download_allowed", "overwrite_allowed", "automatic_restart_allowed"):
            self.assertIn(flag, script)
        self.assertNotIn("innerHTML", script)
        self.assertNotIn("connected=", script)
        self.assertNotIn("/api/generate", script)
        self.assertIn("el('runtime-refresh').onclick=checkRuntimeStatus;", script)
        self.assertIn("checkRuntimeStatus();", script)
        self.assertIn("finally{runtimeBusy=false;", script)
