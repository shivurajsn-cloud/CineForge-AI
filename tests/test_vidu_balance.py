import httpx
import vidu_balance as v

def test_probe(monkeypatch):
    monkeypatch.delenv("CINEFORGE_VIDU_BALANCE_OPT_IN", raising=False)
    monkeypatch.setenv("CINEFORGE_VIDU_API_KEY", "dummy-secret")
    calls = []
    def fake_get(url, **kwargs):
        calls.append(url)
        assert kwargs["headers"]["Authorization"] == "Token dummy-secret"
        assert not kwargs["follow_redirects"]
        return httpx.Response(200, request=httpx.Request("GET", url),
                              json={"remains": [{"type": "test", "credit_remain": 50}]})
    monkeypatch.setattr(v.httpx, "get", fake_get)
    assert v.probe_account()["status"] == "disabled"
    assert not calls
    monkeypatch.setenv("CINEFORGE_VIDU_BALANCE_OPT_IN", "1")
    result = v.probe_account()
    assert calls == [v.URL]
    assert result["reported_packages"] == [{"type": "test", "credit_remain": 50}]
    assert result["free_balance"] is None
    assert not result["claim_enabled"]
    assert not result["paid_generation_enabled"]
    assert "dummy-secret" not in str(result)
