import hashlib
import os
import json
import pytest
from controlled_engine_handoff import prepare_handoff, receive_handoff

@pytest.mark.parametrize("approval",[False,None,1,"true"])
def test_approval(approval):
    with pytest.raises(PermissionError):
        prepare_handoff("{}",approved=approval)

@pytest.mark.parametrize("payload",[None,"","x"*65537,"é"*40000])
def test_payload(payload):
    with pytest.raises(ValueError):
        prepare_handoff(payload,approved=True)

def test_roundtrip():
    fd,config=prepare_handoff("{}",approved=True)
    assert not os.get_inheritable(fd)
    assert config["payload_sha256"]==hashlib.sha256(b"{}").hexdigest()
    assert len(config["secret"])==64
    assert receive_handoff(fd,approved=True)==config
    with pytest.raises(OSError):
        os.fstat(fd)

def test_unique_secrets():
    a,first=prepare_handoff("{}",approved=True)
    b,second=prepare_handoff("{}",approved=True)
    try:
        assert first["secret"]!=second["secret"]
    finally:
        os.close(a)
        os.close(b)

@pytest.mark.parametrize("data",[b"",b"x"*513,b"[]",b"{}",b'{"secret":"bad","payload_sha256":"bad"}'])
def test_bad_config(data):
    fd,w=os.pipe()
    try:
        os.write(w,data)
    finally:
        os.close(w)
    with pytest.raises(ValueError):
        receive_handoff(fd,approved=True)
    with pytest.raises(OSError):
        os.fstat(fd)

def test_open_writer_fails_closed():
    fd,w=os.pipe()
    try:
        with pytest.raises(BlockingIOError):
            receive_handoff(fd,approved=True)
        with pytest.raises(OSError):
            os.fstat(fd)
    finally:
        os.close(w)

def test_non_pipe(tmp_path):
    path=tmp_path/"config"
    path.write_text("{}")
    fd=os.open(path,os.O_RDONLY)
    with pytest.raises(ValueError):
        receive_handoff(fd,approved=True)
    with pytest.raises(OSError):
        os.fstat(fd)

def test_child_process_handoff():
    import subprocess
    import sys
    fd,config=prepare_handoff("{}",approved=True)
    try:
        result=subprocess.run([sys.executable,"-B","-c",
            "import sys,json; from controlled_engine_handoff import receive_handoff; c=receive_handoff(int(sys.argv[1]),approved=True); print(c['payload_sha256'])",
            str(fd)],pass_fds=(fd,),capture_output=True,text=True,timeout=10,check=True)
        assert result.stdout.strip()==config["payload_sha256"]
    finally:
        os.close(fd)
