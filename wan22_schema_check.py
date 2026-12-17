"""Partial schema inspection only, not ComfyUI execution validation."""
from wan22_smoke_plan import smoke_plan

def inspect_schema(data):
    issues = []
    graph = smoke_plan()["workflow"]
    for ident, node in graph.items():
        schema = data.get(node["class_type"]) if isinstance(data, dict) else None
        groups = schema.get("input") if isinstance(schema, dict) else None
        if not isinstance(groups, dict):
            issues.append(f"{ident}: node schema unavailable")
            continue
        required = groups.get("required", {})
        optional = groups.get("optional", {})
        if not isinstance(required, dict) or not isinstance(optional, dict):
            issues.append(f"{ident}: malformed inputs")
            continue
        for name in sorted(set(required) - set(node["inputs"])):
            issues.append(f"{ident}: missing required input {name}")
        for name, value in node["inputs"].items():
            spec = required.get(name, optional.get(name))
            if not isinstance(spec, list) or not spec:
                issues.append(f"{ident}: unknown input {name}")
                continue
            kind = spec[0]
            opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
            if isinstance(value, list):
                if len(value) != 2 or not isinstance(value[0], str) or value[0] not in graph or type(value[1]) is not int or value[1] < 0:
                    issues.append(f"{ident}: invalid link {name}")
                    continue
                source = data.get(graph[value[0]]["class_type"])
                outputs = source.get("output") if isinstance(source, dict) else None
                if not isinstance(outputs, list) or value[1] >= len(outputs):
                    issues.append(f"{ident}: unavailable output {name}")
                elif not isinstance(kind, str) or outputs[value[1]] != kind:
                    issues.append(f"{ident}: incompatible output type {name}")
                continue
            choices = kind if isinstance(kind, list) else opts.get("options") if kind == "COMBO" else None
            if isinstance(choices, list) and value not in choices:
                issues.append(f"{ident}: unavailable choice {name}")
            elif kind == "COMBO" and not isinstance(choices, list):
                issues.append(f"{ident}: unknown choices {name}")
            elif kind in ("INT", "FLOAT"):
                valid = type(value) is int if kind == "INT" else type(value) in (int, float)
                if not valid or any(type(opts.get(k)) in (int,float) and op(value, opts[k]) for k,op in (("min",lambda a,b:a<b),("max",lambda a,b:a>b))):
                    issues.append(f"{ident}: invalid numeric input {name}")
            elif kind == "STRING" and not isinstance(value, str):
                issues.append(f"{ident}: invalid string {name}")
    return {"status": "schema_issues" if issues else "partial_schema_match",
            "issues": issues, "workflow_verified": False,
            "generation_enabled": False, "generation_started": False,
            "t4_verified": False}
