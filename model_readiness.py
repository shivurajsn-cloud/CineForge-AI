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

from workflow_manager import fetch_engine

FILE_FIELDS = {"ckpt_name", "unet_name", "vae_name", "clip_name", "clip_name1", "clip_name2", "clip_name3", "lora_name", "model_name"}

def weight_inventory(model):
    if model not in MODELS:
        return {"status": "invalid_model"}
    workflow = load_workflow(model)
    if not workflow:
        return {"status": "workflow_not_available"}
    result = fetch_engine("/object_info")
    if result.get("status") != "connected":
        return {"status": result.get("status", "unknown")}
    checked, missing, unknown = [], [], []
    for node in workflow.values():
        if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict) or not isinstance(node.get("class_type"), str):
            return {"status": "invalid_workflow"}
        schema = result["data"].get(node["class_type"], {})
        for field, value in node["inputs"].items():
            if field not in FILE_FIELDS or not isinstance(value, str):
                continue
            item = {"node": node["class_type"], "field": field, "file": value}
            inputs = schema.get("input", {})
            spec = inputs.get("required", {}).get(field, inputs.get("optional", {}).get(field))
            choices = spec[0] if isinstance(spec, list) and spec else None
            if not isinstance(choices, list):
                unknown.append(item)
            elif value not in choices:
                missing.append(item)
            else:
                checked.append(item)
    status = "missing_files" if missing else "inventory_incomplete" if unknown or not checked else "advertised_files_available"
    return {"status": status, "checked": checked, "missing": missing, "unknown": unknown,
            "weights_verified": False, "generation_ready": False}
