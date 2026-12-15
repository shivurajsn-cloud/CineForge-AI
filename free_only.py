LOCAL_MODELS = frozenset(("auto", "wan-2.1", "wan-2.2", "framepack", "ltx-video"))

def generation_allowed(model):
    return isinstance(model, str) and model in LOCAL_MODELS

def spending_policy():
    return {"mode": "free_only", "paid_api_enabled": False,
            "credit_purchase_enabled": False, "external_generation_enabled": False,
            "allowed_models": sorted(LOCAL_MODELS),
            "gpu_cost_verified": False}
