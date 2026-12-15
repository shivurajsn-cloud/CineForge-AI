PROVIDERS = ("kling", "pika", "pixverse", "hailuo", "luma", "runway")

POLICIES = {
    "pixverse": {"web_daily_advertised": 30, "web_signup_advertised": 60,
                 "claim_method": "manual_login", "expiry": "end_of_utc_day",
                 "web_api_separate": True, "source": "https://pixverse.ai/en/ai-info-page",
                 "offer_source": "https://pixverse.ai/en",
                 "policy_source": "https://pixverse.ai/en/help-center/credits"},
    "pika": {"web_monthly_advertised": 0, "web_api_separate": True,
             "source": "https://pika.art/faq"},
    "runway": {"api_paid_pricing_documented": True,
               "source": "https://docs.dev.runwayml.com/guides/pricing/"},
}

def credit_status():
    return {
        "mode": "free_only",
        "paid_usage_enabled": False,
        "collection_enabled": False,
        "providers": [
            {"id": provider, "balance": None, "claimable": None,
             "expires_at": None, "status": "unverified",
             "automatic_claim_supported": False,
             "policy": {**POLICIES[provider], "reviewed_on": "2026-12-15"} if provider in POLICIES else None}
            for provider in PROVIDERS
        ]
    }
