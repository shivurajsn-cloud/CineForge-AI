from fastapi.testclient import TestClient
from app import app

def test_dashboard():
    client = TestClient(app)
    html = client.get("/studio").text
    assert 'id="credit-list"' in html
    assert 'id="credit-refresh"' in html
    assert 'Unverified' in html
    for path in ("/api/credits/status", "/api/credits/expiry", "/api/spending-policy", "/api/gpu/fallback"):
        assert path in html
        assert client.get(path).status_code == 200
