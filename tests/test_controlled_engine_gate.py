import asyncio
import hashlib
from types import SimpleNamespace
import pytest
import controlled_engine_gate as module

SECRET = "a"*64
BODY = b'{"prompt":{}}'

class Web:
    middleware = staticmethod(lambda fn: fn)
    json_response = staticmethod(lambda data, status: status)

def gate(**kwargs):
    return module.build_generation_gate(Web, secret=SECRET,
        payload_sha256=hashlib.sha256(BODY).hexdigest(), **kwargs)

def request(**changes):
    async def read():
        return BODY
    values = dict(method="POST", path="/prompt", headers={"Authorization":"Bearer "+SECRET},
                  content_type="application/json", content_length=len(BODY), read=read)
    values.update(changes)
    return SimpleNamespace(**values)

async def handler(request):
    return 200

@pytest.mark.parametrize("approval", [False,None,1,"true"])
def test_approval(approval):
    with pytest.raises(PermissionError):
        gate(approved=approval)

@pytest.mark.parametrize("changes", [
    {"method":"PUT"}, {"path":"/upload/image"}, {"headers":{}},
    {"headers":{"Authorization":"Bearer wrong"}},
    {"content_type":"text/plain"}, {"content_length":None},
    {"content_length":65537}, {"content_length":1},
    {"headers":{"Authorization":"Bearer "+SECRET,"Content-Encoding":"gzip"}},
])
def test_denied(changes):
    assert asyncio.run(gate(approved=True)(request(**changes),handler)) == 403

def test_digest():
    async def read():
        return b"x"*len(BODY)
    assert asyncio.run(gate(approved=True)(request(read=read),handler)) == 403

def test_single_use():
    middleware = gate(approved=True)
    async def run():
        return await asyncio.gather(*(middleware(request(),handler) for _ in range(8)))
    results=asyncio.run(run())
    assert results.count(200)==1
    assert results.count(403)==7

@pytest.mark.parametrize("path", ["/system_stats","/object_info","/queue"])
def test_read_only(path):
    assert asyncio.run(gate(approved=True)(request(method="GET",path=path,headers={}),handler))==200

def test_expiry(monkeypatch):
    clock=[100]
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    middleware=gate(approved=True)
    clock[0]+=60
    assert asyncio.run(middleware(request(),handler))==403


@pytest.mark.parametrize("window",[0,-1,901,True,60.0,"900",None])
def test_invalid_startup_window(window):
    with pytest.raises(ValueError):
        gate(approved=True,startup_window_seconds=window)

@pytest.mark.parametrize("elapsed,expected",[(60,200),(899,200),(900,403),(901,403)])
def test_bounded_startup_window(monkeypatch,elapsed,expected):
    clock=[100]
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    middleware=gate(approved=True,startup_window_seconds=900)
    clock[0]+=elapsed
    assert asyncio.run(middleware(request(),handler))==expected

def test_reads_do_not_extend_window(monkeypatch):
    clock=[100]
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    middleware=gate(approved=True,startup_window_seconds=900)
    clock[0]+=899
    assert asyncio.run(middleware(request(method="GET",path="/queue"),handler))==200
    clock[0]+=1
    assert asyncio.run(middleware(request(),handler))==403

def test_extended_window_still_single_use():
    middleware=gate(approved=True,startup_window_seconds=900)
    assert asyncio.run(middleware(request(),handler))==200
    assert asyncio.run(middleware(request(),handler))==403


@pytest.mark.parametrize("elapsed,expected",[(0,200),(59,200),(60,403),(61,403)])
def test_required_arm_expiry(monkeypatch,elapsed,expected):
    clock=[100]
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    middleware=gate(approved=True,startup_window_seconds=900,require_arm=True)
    async def run():
        assert await middleware(request(),handler)==403
        assert await middleware(request(path="/cineforge/arm"),handler)==200
        assert await middleware(request(path="/cineforge/arm"),handler)==403
        clock[0]+=elapsed
        assert await middleware(request(),handler)==expected
        assert await middleware(request(),handler)==403
    asyncio.run(run())

def test_arm_authentication_and_digest():
    middleware=gate(approved=True,startup_window_seconds=900,require_arm=True)
    async def wrong_body(): return b"x"*len(BODY)
    async def run():
        assert await middleware(request(path="/cineforge/arm",headers={}),handler)==403
        assert await middleware(request(path="/cineforge/arm",read=wrong_body),handler)==403
        assert await middleware(request(),handler)==403
        assert await middleware(request(path="/cineforge/arm"),handler)==200
        assert await middleware(request(),handler)==200
    asyncio.run(run())

def test_arm_cannot_extend_startup_expiry(monkeypatch):
    clock=[100]
    monkeypatch.setattr(module.time,"monotonic",lambda:clock[0])
    middleware=gate(approved=True,startup_window_seconds=900,require_arm=True)
    clock[0]+=899
    assert asyncio.run(middleware(request(path="/cineforge/arm"),handler))==200
    clock[0]+=1
    assert asyncio.run(middleware(request(),handler))==403
