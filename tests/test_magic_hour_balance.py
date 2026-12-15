import httpx
import magic_hour_balance as m

def test_probe(monkeypatch):
    monkeypatch.delenv("CINEFORGE_MAGICHOUR_BALANCE_OPT_IN", raising=False)
    monkeypatch.setenv("CINEFORGE_MAGICHOUR_API_KEY", "dummy-secret")
    calls = []
    def fake_get(url, **kwargs):
        calls.append(url)
        assert kwargs["headers"]["Authorization"] == "Bearer dummy-secret"
        assert not kwargs["follow_redirects"]
        return httpx.Response(200, request=httpx.Request("GET", url), json={"credits": 1000})
    monkeypatch.setattr(m.httpx, "get", fake_get)
    assert m.probe_account()["status"] == "disabled"
    assert not calls
    monkeypatch.setenv("CINEFORGE_MAGICHOUR_BALANCE_OPT_IN", "1")
    result = m.probe_account()
    assert calls == [m.URL]
    assert result["status"] == "account_response_received"
    assert result["free_balance"] is None
    assert not result["claim_enabled"]
    assert "dummy-secret" not in str(result)
