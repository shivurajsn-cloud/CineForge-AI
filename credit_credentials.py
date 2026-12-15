import os
from credit_collector import PROVIDERS

def credential_status():
    return {"providers": [
        {"id": p, "credential_configured": bool(os.getenv("CINEFORGE_" + p.upper() + "_API_KEY", "").strip()),
         "authenticated": False, "claim_enabled": False}
        for p in PROVIDERS
    ]}
