from i2v_candidates import image_video_candidates
from ltx_local_plan import ltx_local_plan

def test_alternative_engines_remain_research_only():
    plan = image_video_candidates()
    assert plan["status"] == "research_only"
    assert plan["generation_enabled"] is False
    assert plan["paid_api_enabled"] is False
    assert plan["download_started"] is False
    assert all(candidate["t4_verified"] is False for candidate in plan["candidates"])

def test_ltx_precision_blocker_is_not_bypassed():
    plan = ltx_local_plan()
    assert plan["status"] == "blocked_pending_precision_validation"
    assert plan["generation_enabled"] is False
