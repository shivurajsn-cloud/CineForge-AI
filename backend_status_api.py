"""Read-only status router; mounting into the main app is a separate step."""
from fastapi import APIRouter, Response
from backend_recovery_bridge import recovery_bridge_plan

router = APIRouter(prefix="/api/backend", tags=["backend-status"])


@router.get("/status")
def backend_status(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return recovery_bridge_plan()
