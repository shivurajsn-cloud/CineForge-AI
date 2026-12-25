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
