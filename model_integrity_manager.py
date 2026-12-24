"""Read-only model verification against explicitly reviewed, pinned digests."""
import re
from pathlib import Path
from backup_integrity_manager import DEFAULT_ROOT, _verify
from recovery_execution_preflight import MODELS

# Publisher digests independently reviewed; see model_checksum_manifest.json.
TRUSTED_SHA256 = {
    "unet": "456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e",
    "text_encoder": "c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68",
    "vae": "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156"
}


def verify_models(root=DEFAULT_ROOT):
    checks = {}
    for name, (relative, size) in MODELS.items():
        expected = TRUSTED_SHA256.get(name)
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            checks[name] = "TRUSTED_CHECKSUM_REQUIRED"
            continue
        try:
            base = Path(root).resolve(strict=True)
            path = base / "models" / relative
            if path.resolve(strict=True) != path or path.stat().st_size != size:
                checks[name] = "SIZE_OR_PATH_MISMATCH"
                continue
            checks[name] = "VERIFIED" if _verify(base, "models/" + relative, expected) else "INTEGRITY_MISMATCH_OR_UNREADABLE"
        except (OSError, ValueError, RuntimeError):
            checks[name] = "MODEL_UNAVAILABLE"
    verified = bool(checks) and all(v == "VERIFIED" for v in checks.values())
    return dict(model_checks=checks, model_integrity_verified=verified,
                status="MODEL_INTEGRITY_VERIFIED" if verified else "MODEL_REVIEW_REQUIRED",
                read_only=True, recovery_allowed=False, recovery_executed=False,
                real_generation_enabled=False)
