"""Unverified experimental graph. Never submits or downloads models."""
from wan22_latent import build_wan22_latent

def build_wan22_workflow(unet, clip, vae, prompt, image=None):
    for name in (unet, clip, vae):
        if not isinstance(name, str) or not name.endswith(".safetensors") or any(c in name for c in ("/", "\\", "\x00", ":")):
            raise ValueError("Expected local safetensors filename")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
        raise ValueError("Invalid prompt")
    if image is not None and (not isinstance(image, str) or not image.endswith(".png") or any(c in image for c in ("/", "\\", "\x00", ":"))):
        raise ValueError("Expected local PNG filename")
    def node(kind, **inputs):
        return {"class_type": kind, "inputs": inputs}
    graph = {
        "1": node("UNETLoader", unet_name=unet, weight_dtype="default"),
        "2": node("CLIPLoader", clip_name=clip, type="wan", device="cpu"),
        "3": node("VAELoader", vae_name=vae),
        "4": node("CLIPTextEncode", clip=["2", 0], text=prompt),
        "5": node("CLIPTextEncode", clip=["2", 0], text="blurry, distorted, low quality"),
        "6": build_wan22_latent("3", "12" if image is not None else None),
        "7": node("ModelSamplingSD3", model=["1", 0], shift=5),
        "8": node("KSampler", model=["7", 0], positive=["4", 0], negative=["5", 0],
                  latent_image=["6", 0], seed=42, steps=12, cfg=5,
                  sampler_name="uni_pc", scheduler="simple", denoise=1),
        "9": node("VAEDecode", samples=["8", 0], vae=["3", 0]),
        "10": node("CreateVideo", images=["9", 0], fps=24),
        "11": node("SaveVideo", video=["10", 0], filename_prefix="video/CineForge_Wan22",
                   format="auto", codec="auto"),
    }
    if image is not None:
        graph["12"] = node("LoadImage", image=image)
    return graph
