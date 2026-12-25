from concurrent.futures import ThreadPoolExecutor
import pytest
import controlled_generation_authorization as auth
from controlled_wan22_job import prepare_test_job

@pytest.fixture
def setup(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(auth.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(auth, "check_generation_readiness", lambda session, prompt, **kw:
        dict(preliminary_ready=True, payload_sha256=prepare_test_job(prompt, approved=True)["payload_sha256"]))
    return auth.GenerationAuthorization(), object(), clock

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(setup, approval):
    store, session, _ = setup
    assert store.authorize(session, "test", approved=approval)["status"] == "APPROVAL_REQUIRED"

def test_readiness_required(setup, monkeypatch):
    store, session, _ = setup
    monkeypatch.setattr(auth, "check_generation_readiness", lambda *a, **kw: {})
    assert store.authorize(session, "test", approved=True)["status"] == "READINESS_REQUIRED"

@pytest.mark.parametrize("fault", ["token", "session", "payload", "expired", "unicode"])
def test_binding(setup, fault):
    store, session, clock = setup
    grant = store.authorize(session, "test", approved=True)
    token, payload = grant["token"], grant["payload"]
    if fault == "expired":
        clock[0] += 60
    assert not store.consume(object() if fault=="session" else session,
        "wrong" if fault=="token" else "é" if fault=="unicode" else token,
        payload+" " if fault=="payload" else payload)

def test_single_use(setup):
    store, session, _ = setup
    grant = store.authorize(session, "test", approved=True)
    assert grant["real_generation_enabled"] is False
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: store.consume(session, grant["token"], grant["payload"]), range(8)))
    assert results.count(True) == 1

def test_replacement(setup):
    store, session, _ = setup
    old = store.authorize(session, "test", approved=True)
    new = store.authorize(session, "test", approved=True)
    assert not store.consume(session, old["token"], old["payload"])
    assert store.consume(session, new["token"], new["payload"])
