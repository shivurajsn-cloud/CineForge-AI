from html.parser import HTMLParser
from pathlib import Path
from fastapi.testclient import TestClient
from app import app

HTML = (Path(__file__).resolve().parents[1] / "studio.html").read_text(encoding="utf-8")

class StudioParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = {}
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.elements.setdefault(attrs["id"], []).append((tag, attrs))

def test_research_controls():
    parser = StudioParser()
    parser.feed(HTML)
    for name in ("i2v-heading", "i2v-refresh", "i2v-model", "i2v-status"):
        assert len(parser.elements[name]) == 1
    tag, attrs = parser.elements["i2v-model"][0]
    assert tag == "select"
    assert "disabled" in attrs
    assert parser.elements["i2v-status"][0][1]["role"] == "status"

def test_read_only_wiring():
    script = HTML.split("let i2vCandidates=", 1)[1].split("\ncheck();", 1)[0]
    assert "api('/api/image-to-video/candidates')" in script
    assert "r.generation_enabled!==false" in script
    assert "c.t4_verified===false" in script
    assert "if(i2vLoading)return" in script
    assert "finally{i2vLoading=false" in script
    assert "textContent" in script
    assert "innerHTML" not in script
    assert "/api/generate" not in script
    assert "method:'POST'" not in script
    assert "el('model').value" not in script

def test_studio_route():
    response = TestClient(app).get("/studio")
    assert response.status_code == 200
    assert 'id="i2v-model" disabled' in response.text
    assert "not a generation selection" in response.text
    assert "Tesla T4 compatibility and generation are not verified" in response.text
