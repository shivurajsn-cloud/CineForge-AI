"""Persist diagnostic history only. Never restore execution permissions."""
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

STATES = frozenset(("CPU_PREVIEW_ONLY", "GPU_RECOVERY_REQUIRED",
                    "ENGINE_IDENTITY_REVIEW", "MANUAL_REVIEW_REQUIRED"))
DEFAULT_ROOT = Path("/content/drive/MyDrive/CineForge-AI/DevelopmentCheckpoints")

def save_checkpoint(state, revision, *, approved=False, root=DEFAULT_ROOT):
    if approved is not True:
        raise PermissionError("Explicit checkpoint write approval required")
    if not isinstance(state, dict) or state.get("status") not in STATES:
        raise ValueError("Invalid diagnostic state")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Invalid revision")
    root = Path(root)
    if not root.is_absolute() or root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("Existing canonical checkpoint directory required")
    record = dict(schema_version=1, recorded_at=datetime.now(timezone.utc).isoformat(),
                  source_revision=revision, historical_status=state["status"],
                  historical_only=True, live_verification_required=True,
                  recovery_allowed=False, execution_ready=False,
                  real_generation_enabled=False, services_started=False)
    path = root / ("recovery_" + uuid.uuid4().hex + ".json")
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    return path
