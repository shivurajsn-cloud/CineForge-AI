"""Offline validation for proposed LTX API workflows, never submission."""
from ltx_research import ltx_research_plan

def ltx_workflow_readiness(workflow=None, inventory=None):
    result = ltx_research_plan()
    result.update(required_nodes=[], missing_nodes=[], structure_valid=False)
    if workflow is None:
        return dict(result, status="workflow_not_available")
    if not isinstance(workflow, dict) or not workflow:
        return dict(result, status="invalid_workflow")
    required = set()
    for key, node in workflow.items():
        if (not isinstance(key, str) or not key or not isinstance(node, dict)
                or not isinstance(node.get("class_type"), str)
                or not node["class_type"].strip()
                or not isinstance(node.get("inputs"), dict)):
            return dict(result, status="invalid_workflow")
        required.add(node["class_type"])
    # This is a candidate family check, not semantic workflow verification.
    if not any(name.startswith("LTXV") for name in required):
        return dict(result, status="ltx_nodes_not_identified")
    result.update(required_nodes=sorted(required), structure_valid=True)
    if (not isinstance(inventory, dict) or inventory.get("status") != "connected"
            or not isinstance(inventory.get("nodes"), list)
            or not all(isinstance(n, str) for n in inventory["nodes"])):
        return dict(result, status="node_inventory_unavailable")
    missing = sorted(required - set(inventory["nodes"]))
    return dict(result, status="missing_nodes" if missing else "nodes_available",
                missing_nodes=missing)
