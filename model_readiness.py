from generation_queue import MODELS, load_workflow
from workflow_manager import available_nodes

def model_readiness(model):
    if model not in MODELS:
        return {"status": "invalid_model"}
    workflow = load_workflow(model)
    if workflow is None:
        return {"status": "workflow_not_available"}
    required = set()
    for node in workflow.values():
        if not isinstance(node, dict) or not isinstance(node.get("class_type"), str) or not isinstance(node.get("inputs"), dict):
            return {"status": "invalid_workflow"}
        required.add(node["class_type"])
    inventory = available_nodes()
    if inventory.get("status") != "connected":
        return {"status": inventory.get("status", "unknown")}
    missing = sorted(required - set(inventory["nodes"]))
    return {"status": "missing_nodes" if missing else "nodes_available",
            "missing_nodes": missing, "weights_verified": False, "generation_ready": False}
