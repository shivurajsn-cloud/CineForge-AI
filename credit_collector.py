PROVIDERS = ("kling", "pika", "pixverse", "hailuo", "luma", "runway")

def credit_status():
    return {
        "mode": "free_only",
        "paid_usage_enabled": False,
        "collection_enabled": False,
        "providers": [
            {"id": provider, "balance": None, "claimable": None,
             "expires_at": None, "status": "unverified",
             "automatic_claim_supported": False}
            for provider in PROVIDERS
        ]
    }
