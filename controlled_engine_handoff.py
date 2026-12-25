"""Private inherited-pipe protocol for a future explicitly approved engine launcher."""
import hashlib
import json
import os
import re
import secrets
import stat

MAX_CONFIG = 512

def prepare_handoff(payload, *, approved=False):
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if not isinstance(payload,str) or not 0<len(payload)<=65536:
        raise ValueError("INVALID_PAYLOAD")
    body=payload.encode("utf-8")
    if len(body)>65536:
        raise ValueError("INVALID_PAYLOAD")
    config={"secret":secrets.token_hex(32),"payload_sha256":hashlib.sha256(body).hexdigest()}
    data=json.dumps(config,separators=(",",":")).encode("ascii")
    read_fd,write_fd=os.pipe()
    try:
        if os.write(write_fd,data)!=len(data):
            raise OSError("INCOMPLETE_HANDOFF")
    except BaseException:
        os.close(read_fd)
        raise
    finally:
        os.close(write_fd)
    return read_fd,config

def receive_handoff(fd, *, approved=False):
    if approved is not True:
        raise PermissionError("APPROVAL_REQUIRED")
    if type(fd) is not int or fd<3:
        raise ValueError("INVALID_DESCRIPTOR")
    try:
        if not stat.S_ISFIFO(os.fstat(fd).st_mode):
            raise ValueError("PIPE_REQUIRED")
        os.set_blocking(fd,False)
        data=bytearray()
        while True:
            chunk=os.read(fd,MAX_CONFIG+1-len(data))
            if not chunk:
                break
            data.extend(chunk)
            if len(data)>MAX_CONFIG:
                raise ValueError("OVERSIZED_HANDOFF")
        config=json.loads(data)
        if not isinstance(config,dict) or set(config)!={"secret","payload_sha256"}:
            raise ValueError("INVALID_HANDOFF")
        if not all(isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) for value in config.values()):
            raise ValueError("INVALID_HANDOFF")
        return config
    finally:
        os.close(fd)
