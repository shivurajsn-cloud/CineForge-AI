"""Read-only compatibility gate for the reviewed CUDA recovery snapshot."""
import platform
import importlib

EXPECTED = {
    "python": "3.13.18",
    "architecture": "x86_64",
    "torch": "2.14.1+cu130",
    "cuda": "13.0",
}


def detect_runtime():
    evidence = dict(python=platform.python_version(),
                    architecture=platform.machine(),
                    torch=None, cuda=None, gpu_available=None,
                    probe_ok=False)
    try:
        torch = importlib.import_module("torch")
        evidence.update(torch=str(torch.__version__),
                        cuda=torch.version.cuda,
                        gpu_available=bool(torch.cuda.is_available()),
                        probe_ok=True)
    except Exception as exc:
        evidence["probe_error"] = type(exc).__name__
    return evidence


def plan_recovery(evidence=None):
    """Compatibility is necessary, never sufficient, for recovery approval."""
    if evidence is None:
        evidence = detect_runtime()
    if not isinstance(evidence, dict):
        evidence = {}
    checks = {key: evidence.get(key) == value
              for key, value in EXPECTED.items()}
    gpu = evidence.get("gpu_available")
    probe_ok = evidence.get("probe_ok") is True
    compatible = probe_ok and gpu is True and all(checks.values())
    if not probe_ok or type(gpu) is not bool:
        status = "RUNTIME_PROBE_REVIEW_REQUIRED"
    elif gpu is False:
        status = "CPU_PREVIEW_ONLY"
    elif not compatible:
        status = "INCOMPATIBLE_RUNTIME"
    else:
        status = "RECOVERY_PREFLIGHT_REQUIRED"
    return dict(status=status, checks=checks,
                runtime_compatible=compatible,
                gpu_available=gpu if type(gpu) is bool else None,
                next_action="VERIFY_BACKUPS_AND_REQUEST_APPROVAL" if compatible
                else "KEEP_EXISTING_PREVIEW",
                read_only=True, mock_only=True,
                recovery_allowed=False, recovery_executed=False,
                real_generation_enabled=False, services_started=False,
                automatic_startup_enabled=False,
                automatic_restart_allowed=False,
                automatic_install_allowed=False,
                automatic_download_allowed=False, overwrite_allowed=False)
