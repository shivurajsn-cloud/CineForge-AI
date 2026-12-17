"""Inspect advertised loader choices; never infer local file integrity."""
from wan22_weights import wan22_weights_plan

LOADERS = {
    "diffusion_models": ("UNETLoader", "unet_name"),
    "text_encoders": ("CLIPLoader", "clip_name"),
    "vae": ("VAELoader", "vae_name"),
}

def model_inventory(response):
    data = response.get("data") if isinstance(response, dict) and response.get("status") == "connected" else None
    result = {"available": [], "missing": [], "unknown": [],
              "weights_verified": False, "generation_enabled": False,
              "download_started": False, "paid_api_enabled": False}
    for entry in wan22_weights_plan()["files"]:
        node, field = LOADERS[entry["folder"]]
        schema = data.get(node) if isinstance(data, dict) else None
        inputs = schema.get("input") if isinstance(schema, dict) else None
        spec = None
        if isinstance(inputs, dict):
            for group in ("required", "optional"):
                fields = inputs.get(group)
                if isinstance(fields, dict) and field in fields:
                    spec = fields[field]
                    break
        choices = spec[0] if isinstance(spec, list) and spec else None
        if choices == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
            choices = spec[1].get("options")
        if not isinstance(choices, list) or not all(isinstance(v, str) for v in choices):
            key = "unknown"
        else:
            key = "available" if entry["filename"] in choices else "missing"
        result[key].append(entry["filename"])
    result["status"] = ("missing_files" if result["missing"] else
                        "inventory_incomplete" if result["unknown"] else
                        "advertised_files_available")
    return result
