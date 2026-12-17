from pathlib import Path
from fastapi.testclient import TestClient
from app import app

HTML = (Path(__file__).resolve().parents[1] / "studio.html").read_text(encoding="utf-8")

def test_dashboard_served():
    response = TestClient(app).get("/studio")
    assert response.status_code == 200
    assert 'id="wan22-refresh"' in response.text
    assert 'id="wan22-status" role="status"' in response.text

def test_read_only_dashboard():
    script = HTML.split("let wan22Checking=false;", 1)[1].split("check();", 1)[0]
    assert "api('/api/image-to-video/wan22/readiness')" in script
    assert "api('/api/image-to-video/wan22/weights')" in script
    assert "method:" not in script
    assert "innerHTML" not in script
    assert "textContent=lines.join" in script
    assert "runtime.generation_enabled!==false" in script
    assert "weights.generation_enabled!==false" in script

def test_refresh_guard_and_cleanup():
    script = HTML.split("let wan22Checking=false;", 1)[1]
    assert "if(wan22Checking)return;" in script
    assert "wan22Checking=true" in script
    assert "finally{wan22Checking=false;el('wan22-refresh').disabled=false;}" in script
    assert "Readiness check failed:" in script

def test_experimental_selection_disabled():
    assert '<option value="wan-2.2" disabled>' in HTML
    assert "el('model').value==='wan-2.2')return;" in HTML
