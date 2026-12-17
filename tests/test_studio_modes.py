from fastapi.testclient import TestClient
from app import app

def test_studio_modes():
    html = TestClient(app).get("/studio").text
    assert '<select id="mode" disabled>' in html
    for mode in ("fast", "balanced", "quality"):
        assert f'<option value="{mode}">' in html
    assert "el('mode').disabled=busy||recommending||el('model').value!=='wan-2.1'" in html
    assert "mode:el('mode').value" in html
    assert "i<720" in html
    assert "Balanced remains experimental" in html
