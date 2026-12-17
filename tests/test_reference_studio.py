from pathlib import Path
from html.parser import HTMLParser
from fastapi.testclient import TestClient
from app import app

class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = {}
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.elements
            self.elements[attrs["id"]] = (tag, attrs)

def test_reference_markup():
    html = Path(__file__).resolve().parents[1].joinpath("studio.html").read_text()
    parser = Elements()
    parser.feed(html)
    elements = parser.elements
    assert elements["reference-file"][1]["type"] == "file"
    assert elements["reference-file"][1]["accept"] == "image/jpeg,image/png,image/webp"
    assert "hidden" in elements["reference-preview"][1]
    assert "disabled" in elements["reference-upload"][1]
    assert "disabled" in elements["reference-clear"][1]
    assert elements["reference-status"][1]["role"] == "status"
    assert elements["reference-motion"][1]["maxlength"] == "4000"

def test_reference_wiring():
    html = Path(__file__).resolve().parents[1].joinpath("studio.html").read_text()
    assert "api('/api/reference-images',{method:'POST'" in html
    assert "body:referenceFile" in html
    assert "file.size>10*1024*1024" in html
    assert "URL.revokeObjectURL(referenceUrl)" in html
    assert "if(!referenceFile||referenceUploading)return" in html
    assert "finally{referenceUploading=false" in html
    assert "Clearing selection does not delete an uploaded server copy" in html
    assert "Image-to-video generation is not enabled" in html

def test_served_studio():
    response = TestClient(app).get("/studio")
    assert response.status_code == 200
    assert 'id="reference-file"' in response.text
    assert 'id="reference-upload"' in response.text
    assert "/api/reference-images" in response.text
