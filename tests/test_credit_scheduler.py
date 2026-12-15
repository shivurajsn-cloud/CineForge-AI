from credit_scheduler import daily_review

def test_daily_review():
    result = daily_review()
    assert result["mode"] == "policy_review_only"
    assert result["claim_requests_sent"] == 0
    assert not result["review"]["live_checked"]
    assert all(p["collected"] is None for p in result["review"]["providers"])
