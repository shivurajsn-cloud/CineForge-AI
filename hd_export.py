"""Local FFmpeg export, not native HD generation or AI super-resolution."""
from pathlib import Path
import subprocess

def export_hd(source, destination):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if not source.is_file() or source == destination:
        raise ValueError("A distinct existing source is required")
    if destination.suffix.lower() != ".mp4":
        raise ValueError("Destination must be MP4")
    if destination.exists():
        raise FileExistsError(destination)
    command = [
        "ffmpeg", "-nostdin", "-n", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a:0?",
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
        str(destination),
    ]
    subprocess.run(command, check=True, timeout=600)
    return {"status": "exported", "width": 1280, "height": 720,
            "native_hd": False, "ai_upscaled": False, "path": str(destination)}
