"""Approved subprocess probe of recovered packages; no service startup."""
import json
import os
from pathlib import Path
import subprocess
import sys
from runtime_compatibility_manager import plan_recovery
from recovered_component_layout import SANDBOX
from recovered_gpu_capacity import review_gpu_capacity

PACKAGES = ("torch", "torchvision", "torchaudio", "numpy", "PIL", "safetensors",
            "transformers", "tokenizers", "aiohttp", "yaml", "scipy", "einops",
            "psutil", "tqdm", "av")

SYSTEM_ROOTS = ("/usr/local/lib/python3.13/dist-packages", "/usr/lib/python3/dist-packages")

PROBE = """
import importlib, json, platform, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0, sys.argv[1])
packages = json.loads(sys.argv[2])
system_roots = tuple(Path(p) for p in json.loads(sys.argv[3]))
system_roots = tuple(p for p in system_roots if p.is_dir() and p.resolve() == p)
for p in system_roots:
    if str(p) not in sys.path:
        sys.path.append(str(p))
checks = {}
origins = {}
for name in packages:
    try:
        module = importlib.import_module(name)
        origin = Path(module.__file__).resolve(strict=True)
        origins[name] = str(origin)
        checks[name] = origin.is_relative_to(root) or (name != "av" and any(origin.is_relative_to(p) for p in system_roots))
    except Exception:
        checks[name] = False
import torch
memory = {}
if torch.cuda.is_available() and all(checks.values()):
    try:
        device = torch.cuda.current_device()
        free, total = torch.cuda.mem_get_info(device)
        memory = dict(gpu_available=True, device_index=device,
                      device_name=torch.cuda.get_device_name(device),
                      total_bytes=int(total), free_bytes=int(free))
    except Exception:
        memory = {}
print(json.dumps(dict(python=platform.python_version(), architecture=platform.machine(),
    torch=str(torch.__version__), cuda=torch.version.cuda,
    gpu_available=bool(torch.cuda.is_available()), probe_ok=True,
    imports=checks, origins=origins, gpu_memory=memory)))
"""

def probe_recovered_runtime(layout, *, approved=False):
    result = dict(status="APPROVAL_REQUIRED", runtime_compatible=False,
                  imports_verified=False, production_recovery_allowed=False,
                  services_started=False, real_generation_enabled=False)
    if approved is not True:
        return result
    try:
        if layout.get("status") != "LAYOUT_REVIEW_REQUIRED" or layout.get("layout_ready") is not True:
            raise ValueError("LAYOUT_REQUIRED")
        path = Path(layout["site_packages"])
        if (path.resolve(strict=True) != path or not path.is_dir()
                or path.parent.parent != SANDBOX or path.name != "site-packages"
                or SANDBOX.resolve(strict=True) != SANDBOX):
            raise ValueError("UNSAFE_PACKAGE_PATH")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HF_HUB_OFFLINE="1",
                   TRANSFORMERS_OFFLINE="1", HF_DATASETS_OFFLINE="1", PIP_NO_INDEX="1")
        completed = subprocess.run([sys.executable, "-I", "-B", "-c", PROBE,
                                    str(path), json.dumps(PACKAGES), json.dumps(SYSTEM_ROOTS)],
                                   cwd=str(path.parent), env=env, capture_output=True,
                                   text=True, timeout=180, check=True)
        evidence = json.loads(completed.stdout.splitlines()[-1])
        origins = evidence.get("origins", {})
        imports_ok = (isinstance(evidence.get("imports"), dict)
                      and set(evidence["imports"]) == set(PACKAGES)
                      and all(v is True for v in evidence["imports"].values())
                      and isinstance(origins, dict) and set(origins) == set(PACKAGES)
                      and all(isinstance(value, str) and Path(value).is_absolute()
                              and Path(value).resolve(strict=True) == Path(value)
                              and (Path(value).is_relative_to(path) or
                                   (name != "av" and any(Path(root).is_dir() and Path(root).resolve() == Path(root)
                                       and Path(value).is_relative_to(Path(root)) for root in SYSTEM_ROOTS)))
                              for name, value in origins.items()))
        plan = plan_recovery(evidence)
        compatible = imports_ok and plan["runtime_compatible"] is True
        return dict(result, status="RUNTIME_VERIFIED" if compatible else plan["status"] if imports_ok else "IMPORT_REVIEW_REQUIRED",
                    runtime_compatible=compatible, imports_verified=imports_ok,
                    evidence=evidence, gpu_capacity=review_gpu_capacity(evidence.get("gpu_memory")),
                    gpu_capacity_preliminary_passed=(compatible and review_gpu_capacity(evidence.get("gpu_memory")).get("preliminary_capacity_passed") is True))
    except Exception:
        return dict(result, status="RUNTIME_PROBE_REVIEW_REQUIRED")


def verify_engine_imports(package_path):
    """Fail closed on unexpected origins in the actual engine process."""
    import importlib
    root = Path(package_path).resolve(strict=True)
    trusted = tuple(Path(p) for p in SYSTEM_ROOTS
                    if Path(p).is_dir() and Path(p).resolve() == Path(p))
    for name in PACKAGES:
        module = importlib.import_module(name)
        origin = Path(module.__file__).resolve(strict=True)
        if not (origin.is_relative_to(root) or
                (name != "av" and any(origin.is_relative_to(p) for p in trusted))):
            raise ValueError("ENGINE_IMPORT_ORIGIN_REVIEW_REQUIRED:" + name)
    return True
