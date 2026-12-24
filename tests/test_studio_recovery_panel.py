from pathlib import Path

def test_recovery_panel_contract():
    html = (Path(__file__).resolve().parents[1] / "studio.html").read_text()
    for element in ("recovery-heading", "recovery-status", "recovery-details", "recovery-refresh"):
        assert html.count('id="' + element + '"') == 1
    script = html.split("let recoveryBusy=false;", 1)[1].split("\ncheck();", 1)[0]
    assert script.count("fetch(") == 1
    assert "fetch('/api/runtime/recovery-state'" in script
    for token in ("method:'GET'", "cache:'no-store'", "redirect:'error'", "r.read_only!==true", "r.mock_only!==true", "locks.every(k=>r[k]===false)", "real_generation_enabled", "recovery_allowed", "r.next_action!==states[r.status][1]"):
        assert token in script
    for state in ("CPU_PREVIEW_ONLY", "GPU_RECOVERY_REQUIRED", "ENGINE_IDENTITY_REVIEW", "MANUAL_REVIEW_REQUIRED"):
        assert state in script
    assert "innerHTML" not in script
    assert "method:'POST'" not in script
    assert "el('recovery-refresh').onclick=checkRecoveryState" in script
