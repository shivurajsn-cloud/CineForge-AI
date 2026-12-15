from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    assert client.get('/api/health').json() == {'status': 'ok', 'generation_ready': False}

def test_models():
    response = client.get('/api/models')
    assert response.status_code == 200
    assert len(response.json()) == 4


def test_studio():
    response = client.get('/studio')
    assert response.status_code == 200
    assert 'text/html' in response.headers['content-type']
    assert 'CineForge AI' in response.text
