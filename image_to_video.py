"""Image-to-video capability registry; no upload or generation yet."""
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class ImageVideoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: Literal["wan-2.1-i2v", "wan-2.2-i2v", "framepack"]
    image_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    prompt: str = Field(min_length=1, max_length=4000)

def image_video_capabilities():
    return {
        "status": "foundation",
        "models": [
            {"id": name, "workflow_ready": False, "weights_verified": False,
             "generation_enabled": False}
            for name in ("wan-2.1-i2v", "wan-2.2-i2v", "framepack")
        ],
        "upload_enabled": False,
        "generation_enabled": False,
        "paid_api_enabled": False,
        "identity_consistency_verified": False,
    }
