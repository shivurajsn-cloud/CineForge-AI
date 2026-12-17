from ltx_local_plan import ltx_local_plan

def test_upstream_precision_blocker():
    plan = ltx_local_plan()
    assert plan["target_gpu"] == "Tesla T4"
    assert plan["upstream_precision"] == "bfloat16"
    assert plan["status"] == "blocked_pending_precision_validation"
    assert plan["upstream_steps"] == 8
    assert plan["checkpoint"] == "ltxv-2b-0.9.6-distilled-04-25.safetensors"

def test_local_plan_never_enables_execution():
    plan = ltx_local_plan()
    for flag in ("generation_enabled", "weights_verified", "license_reviewed",
                 "t4_verified", "download_started", "paid_api_enabled",
                 "prompt_enhancement_enabled"):
        assert plan[flag] is False

def test_local_plan_isolation():
    plan = ltx_local_plan()
    plan["generation_enabled"] = True
    assert ltx_local_plan()["generation_enabled"] is False
