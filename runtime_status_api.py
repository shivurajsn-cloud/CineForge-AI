"""Read-only runtime status for the local Studio."""
from fastapi import APIRouter, Response
from runtime_compatibility_manager import plan_recovery

router = APIRouter(prefix="/api/runtime", tags=["runtime-status"])


@router.get("/status")
def runtime_status(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return plan_recovery()
