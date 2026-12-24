"""Read-only model verification against explicitly reviewed, pinned digests."""
import re
from pathlib import Path
from backup_integrity_manager import DEFAULT_ROOT, _verify
from recovery_execution_preflight import MODELS

# No trusted model digests have been established yet.
# Populate only after independent provenance review, never from a live scan.
TRUSTED_SHA256 = {}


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
    verified = all(v == "VERIFIED" for v in checks.values())
    return dict(model_checks=checks, model_integrity_verified=verified,
                status="MODEL_INTEGRITY_VERIFIED" if verified else "MODEL_REVIEW_REQUIRED",
                read_only=True, recovery_allowed=False, recovery_executed=False,
                real_generation_enabled=False)
