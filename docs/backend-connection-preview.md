# Backend connection preview

This isolated preview is not the production CineForge application. It does not apply engine configuration, authenticate engine identity, start services, execute recovery, or enable generation.

## CPU verification

Foundation CI run 267 at commit 9197a86f447b4d917d687a78578f9e06b9e20e9a reported 367 passed tests, 33 passed subtests and one test warning. Browser JavaScript and actual ComfyUI connectivity were not verified by that run.

## Optional local preview

With the existing dependencies already available, run from the repository root:

```sh
python -m uvicorn backend_connection_preview:app --host 127.0.0.1 --port 7863
```

Check that the port is free first. Open http://127.0.0.1:7863/ locally. Do not expose the preview publicly. The only application routes are GET / and GET /api/backend/status. The engine probe uses GET http://127.0.0.1:8188/system_stats with redirects and proxies disabled. A matching response is only a candidate, not proof of engine identity.

## Remaining verification

- Browser rendering and status refresh.
- Actual local engine candidate detection and identity verification.
- Explicitly approved production integration with the existing application.
- Guarded recovery and startup on a compatible runtime.

No runtime reset, installation, model download, service restart or generation is required for the preview. A disconnected Colab runtime cannot be started by this preview.
