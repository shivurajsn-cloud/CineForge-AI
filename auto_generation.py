from model_selector import recommend_model
from model_readiness import model_readiness, weight_inventory
from generation_queue import submit_generation

def auto_generate(prompt):
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
        return {"status": "invalid_request"}
    candidate = recommend_model()
    if candidate.get("status") != "candidate":
        return candidate
    model = candidate["model"]
    nodes = model_readiness(model)
    if nodes.get("status") != "nodes_available":
        return {"status": "preflight_blocked", "model": model, "details": nodes}
    weights = weight_inventory(model)
    if weights.get("status") != "advertised_files_available":
        return {"status": "preflight_blocked", "model": model, "details": weights}
    return {**submit_generation(model, prompt), "model": model}
