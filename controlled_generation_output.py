"""Read-only verification of the single expected Wan SaveVideo output."""
import json
import re
import stat
import subprocess
from pathlib import Path

SANDBOX = Path("/content/cineforge_recovery_tests")

def verify_generation_output(layout, history, *, approved=False):
    result={"status":"VIDEO_OUTPUT_REVIEW_REQUIRED","verified":False}
    if approved is not True:
        return dict(result,status="APPROVAL_REQUIRED")
    try:
        if history.get("status")!="GENERATION_COMPLETED" or history.get("completed") is not True:
            return result
        source=Path(layout["source"])
        if not source.is_absolute() or source.resolve(strict=True)!=source or source.name!="ComfyUI":
            return result
        if source.parent.parent!=SANDBOX:
            return result
        node=history["outputs"]["11"]
        items=node.get("videos",node.get("images"))
        if not isinstance(items,list) or len(items)!=1:
            return result
        item=items[0]
        name=item["filename"]
        if item.get("type")!="output" or item.get("subfolder")!="video":
            return result
        if not isinstance(name,str) or not re.fullmatch(r"CineForge_Wan22_[0-9]+_?\.mp4",name):
            return result
        path=source/"output"/"video"/name
        if path.resolve(strict=True)!=path:
            return result
        before=path.stat()
        if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=512*1024**2:
            return result
        probe=subprocess.run(["ffprobe","-v","error","-show_entries",
            "format=format_name,duration:stream=codec_type,width,height",
            "-of","json",str(path)],capture_output=True,text=True,timeout=30,check=True)
        if len(probe.stdout)>65536:
            return result
        data=json.loads(probe.stdout)
        video=[s for s in data["streams"] if s.get("codec_type")=="video"]
        if len(video)!=1 or video[0].get("width")!=512 or video[0].get("height")!=320:
            return result
        if "mp4" not in data["format"]["format_name"].split(","):
            return result
        duration=float(data["format"]["duration"])
        if not 0.5<=duration<=1.0:
            return result
        after=path.stat()
        if path.resolve(strict=True)!=path or any(getattr(before,k)!=getattr(after,k) for k in
                ("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns")):
            return result
        return dict(result,status="VIDEO_OUTPUT_VERIFIED",verified=True,path=str(path),
                    size_bytes=after.st_size,width=512,height=320,duration_seconds=duration)
    except Exception:
        return result
