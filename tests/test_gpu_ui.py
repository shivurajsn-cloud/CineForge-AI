from fastapi.testclient import TestClient
from app import app

def test_gpu_ui_markup():
    html = TestClient(app).get("/studio").text
    assert '<option value="auto">' in html
    assert 'id="generate" disabled' in html
    assert "connected=r.status==='local_candidate'" in html
    assert "api('/api/gpu/fallback')" in html
    assert "!connected||busy||checking" in html
