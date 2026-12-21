"""Isolated preview application, not the production generation app."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from backend_status_api import router

app = FastAPI(title="CineForge Backend Connection Preview",
              docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(router)


@app.get("/")
def preview():
    return FileResponse(Path(__file__).resolve().with_name("backend_status_panel.html"),
                        media_type="text/html",
                        headers={"Cache-Control": "no-store"})
