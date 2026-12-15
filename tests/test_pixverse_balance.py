import httpx
import pixverse_balance as p

def test_probe(monkeypatch):
    monkeypatch.delenv("CINEFORGE_PIXVERSE_BALANCE_OPT_IN", raising=False)
    monkeypatch.setenv("CINEFORGE_PIXVERSE_API_KEY", "test-secret")
    def fake_get(url, **kwargs):
        assert url == p.URL
        assert kwargs["headers"]["API-KEY"] == "test-secret"
        assert not kwargs["follow_redirects"]
        return httpx.Response(200, request=httpx.Request("GET", url),
                              json={"ErrCode": 0, "Resp": {"credits": 100}})
    monkeypatch.setattr(p.httpx, "get", fake_get)
    assert p.probe_account()["status"] == "disabled"
    monkeypatch.setenv("CINEFORGE_PIXVERSE_BALANCE_OPT_IN", "1")
    result = p.probe_account()
    assert result["status"] == "account_response_received"
    assert result["free_balance"] is None
    assert not result["claim_enabled"]
    assert "test-secret" not in str(result)
