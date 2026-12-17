"""Local reference image storage; no engine submission."""
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 16_000_000
FORMATS = {"JPEG", "PNG", "WEBP"}

def store_reference(data: bytes, root):
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Image must be between 1 byte and 10 MiB")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in FORMATS or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Only still JPEG, PNG and WEBP are supported")
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("Image exceeds pixel limit")
            image.load()
            normalized = ImageOps.exif_transpose(image).convert("RGB")
            normalized.thumbnail((1920, 1920))
            normalized.info.clear()
            width, height = normalized.size
            buffer = BytesIO()
            normalized.save(buffer, format="PNG")
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid image") from exc
    if buffer.tell() > MAX_BYTES:
        raise ValueError("Normalized image exceeds storage limit")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    image_id = uuid4().hex
    target = root / (image_id + ".png")
    with target.open("xb") as file:
        file.write(buffer.getvalue())
    return {"image_id": image_id, "width": width, "height": height,
            "format": "PNG", "generation_started": False}
