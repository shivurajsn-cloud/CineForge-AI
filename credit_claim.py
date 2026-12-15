from credit_collector import PROVIDERS
from credit_credentials import credential_status

def claim_preflight(provider):
    if provider not in PROVIDERS:
        return {"status": "invalid_provider", "allowed": False}
    account = next(p for p in credential_status()["providers"] if p["id"] == provider)
    return {"provider": provider, "status": "blocked",
            "allowed": False, "credential_configured": account["credential_configured"],
            "official_claim_permission_verified": False,
            "zero_cost_verified": False, "request_sent": False,
            "reason": "no_verified_free_claim_adapter"}
