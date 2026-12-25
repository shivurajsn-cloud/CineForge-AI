import json
from types import SimpleNamespace
import pytest
import controlled_generation_output as module

@pytest.mark.parametrize("fault",[None,"approval","pending","traversal","symlink","missing","empty","wrong_type","wrong_folder","resolution","duration","format","probe_failure","changed"])
def test_output_verification(tmp_path,monkeypatch,fault):
    monkeypatch.setattr(module,"SANDBOX",tmp_path)
    source=tmp_path/"workspace"/"ComfyUI"
    folder=source/"output"/"video"
    folder.mkdir(parents=True)
    name="CineForge_Wan22_00001_.mp4"
    path=folder/name
    if fault=="symlink":
        target=tmp_path/"outside.mp4"
        target.write_bytes(b"video")
        path.symlink_to(target)
    elif fault!="missing":
        path.write_bytes(b"" if fault=="empty" else b"video")
    history={"status":"GENERATION_COMPLETED","completed":True,"outputs":{"11":{"images":[{
        "filename":"../"+name if fault=="traversal" else name,
        "type":"input" if fault=="wrong_type" else "output",
        "subfolder":"other" if fault=="wrong_folder" else "video"}]}}}
    if fault=="pending": history["completed"]=False
    calls=[]
    def probe(args,**kwargs):
        calls.append(args)
        if fault=="probe_failure": raise RuntimeError()
        if fault=="changed": path.write_bytes(b"changed")
        return SimpleNamespace(stdout=json.dumps({"streams":[{"codec_type":"video",
            "width":640 if fault=="resolution" else 512,"height":320}],
            "format":{"format_name":"avi" if fault=="format" else "mov,mp4",
            "duration":"2" if fault=="duration" else "0.708333"}}))
    monkeypatch.setattr(module.subprocess,"run",probe)
    result=module.verify_generation_output({"source":str(source)},history,approved=fault!="approval")
    assert result["verified"] is (fault is None)
    if fault is None:
        assert result["path"]==str(path)
        assert result["size_bytes"]==5
    if fault in ("approval","pending","traversal","symlink","missing","empty","wrong_type","wrong_folder"):
        assert not calls
