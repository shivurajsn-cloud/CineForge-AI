from fastapi.testclient import TestClient
from app import app

def test_optimization_controls():
    response = TestClient(app).get("/studio")
    assert response.status_code == 200
    html = response.text
    assert 'id="preference" disabled' in html
    assert 'id="recommend" disabled' in html
    assert 'id="recommendation" role="status"' in html
    for preference in ("speed", "balanced", "quality"):
        assert f'value="{preference}"' in html

def test_recommendation_wiring():
    html = TestClient(app).get("/studio").text
    assert "/api/generation/recommend?preference=" in html
    assert "encodeURIComponent(el('preference').value)" in html
    assert "el('mode').value=r.mode" in html
    assert "r.gpu.free_gib" in html
    assert "r.reference_t4_seconds" in html
    assert "not a prediction" in html
    assert "Memory safety not verified" in html

def test_recommendation_guards():
    html = TestClient(app).get("/studio").text
    assert "el('recommend').disabled=!connected||busy||checking||recommending" in html
    assert "el('generate').disabled=!connected||busy||checking||recommending" in html
    assert "if(!connected||busy||checking||recommending||el('model').value!=='wan-2.1')return;" in html
    assert "finally{recommending=false;sync();}" in html
