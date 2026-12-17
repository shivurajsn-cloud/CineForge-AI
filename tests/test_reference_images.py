from io import BytesIO
import importlib
import re
import pytest
from PIL import Image
from fastapi.testclient import TestClient
import reference_images as refs

backend = importlib.import_module("app")
URL = "/api/reference-images"

def picture(fmt="PNG", size=(64, 32)):
    buffer = BytesIO()
    Image.new("RGB", size, "blue").save(buffer, format=fmt)
    return buffer.getvalue()

@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_normalize(tmp_path, fmt):
    result = refs.store_reference(picture(fmt), tmp_path)
    assert re.fullmatch("[a-f0-9]{32}", result["image_id"])
    with Image.open(tmp_path / (result["image_id"] + ".png")) as image:
        assert image.format == "PNG"
        assert image.size == (64, 32)
    assert result["generation_started"] is False

def test_resize(tmp_path):
    result = refs.store_reference(picture(size=(2000, 1000)), tmp_path)
    assert (result["width"], result["height"]) == (1920, 960)

@pytest.mark.parametrize("data", [b"", b"not an image", picture("GIF")])
def test_invalid(tmp_path, data):
    with pytest.raises(ValueError):
        refs.store_reference(data, tmp_path)
    assert not list(tmp_path.iterdir())

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CINEFORGE_REFERENCE_UPLOAD_ENABLED", "1")
    monkeypatch.setenv("CINEFORGE_REFERENCE_DIR", str(tmp_path))
    return TestClient(backend.app)

def test_upload(client, tmp_path):
    response = client.post(URL, content=picture(), headers={"content-type": "image/png"})
    assert response.status_code == 200
    assert (tmp_path / (response.json()["image_id"] + ".png")).is_file()

def test_disabled(client, monkeypatch):
    monkeypatch.delenv("CINEFORGE_REFERENCE_UPLOAD_ENABLED")
    assert client.post(URL, content=picture(), headers={"content-type": "image/png"}).status_code == 503

def test_wrong_type(client):
    assert client.post(URL, content=b"test", headers={"content-type": "text/plain"}).status_code == 415

def test_cross_origin(client):
    assert client.post(URL, content=picture(), headers={"content-type": "image/png", "origin": "https://example.com"}).status_code == 403

def test_size_limit(client, monkeypatch):
    monkeypatch.setattr(backend, "MAX_BYTES", 8)
    assert client.post(URL, content=picture(), headers={"content-type": "image/png"}).status_code == 413

def test_corrupt_upload(client):
    assert client.post(URL, content=b"bad", headers={"content-type": "image/png"}).status_code == 422
