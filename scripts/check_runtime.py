import json
import shutil
import subprocess

def check_runtime():
    result = {"disk_free_gib": round(shutil.disk_usage(".").free / 1024**3, 2), "cuda_available": False, "devices": []}
    try:
        import torch
        result["cuda_available"] = torch.cuda.is_available()
        if result["cuda_available"]:
            for i in range(torch.cuda.device_count()):
                p = torch.cuda.get_device_properties(i)
                result["devices"].append({"name": p.name, "vram_gib": round(p.total_memory / 1024**3, 2)})
    except ImportError:
        result["error"] = "torch_not_installed"
    except RuntimeError:
        result["error"] = "cuda_probe_failed"
    return result

if __name__ == "__main__":
    print(json.dumps(check_runtime(), indent=2))
