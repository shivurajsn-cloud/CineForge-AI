from credit_collector import credit_status

def test_policy_is_not_balance():
    providers = {p["id"]: p for p in credit_status()["providers"]}
    assert providers["pixverse"]["policy"]["web_daily_advertised"] == 30
    assert providers["pixverse"]["policy"]["web_api_separate"] is True
    assert providers["pika"]["policy"]["web_monthly_advertised"] == 0
    assert providers["kling"]["policy"] is None
    for p in providers.values():
        assert p["balance"] is None
        assert p["claimable"] is None
        assert not p["automatic_claim_supported"]
