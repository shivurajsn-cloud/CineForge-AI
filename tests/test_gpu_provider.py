import pytest
import gpu_provider as p

@pytest.mark.parametrize("key,expected", [("COLAB_RELEASE_TAG","colab"),("KAGGLE_KERNEL_RUN_TYPE","kaggle"),(None,"local_or_other")])
def test_provider(monkeypatch,key,expected):
    for name in ("COLAB_RELEASE_TAG","COLAB_GPU","KAGGLE_KERNEL_RUN_TYPE","KAGGLE_URL_BASE"):
        monkeypatch.delenv(name,raising=False)
    if key:
        monkeypatch.setenv(key,"test")
    monkeypatch.setattr(p,"gpu_plan",lambda: {"status":"not_configured"})
    result = p.provider_status()
    assert result["backend_environment"] == expected
    assert result["engine"]["status"] == "not_configured"
    assert result["automatic_switching"] is False
