"""Experimental node fragment, not a complete or executable workflow."""

def build_wan22_latent(vae_node_id, image_node_id=None, width=512, height=320, frames=17):
    for value in (vae_node_id, image_node_id):
        if value is not None and (not isinstance(value, str) or not value.isascii() or not value.isdigit()):
            raise ValueError("Expected numeric node ID")
    if vae_node_id is None:
        raise ValueError("VAE node required")
    if any(type(v) is not int or v < 32 or v > 640 or v % 32 for v in (width, height)):
        raise ValueError("Experimental dimensions must be multiples of 32 within 32..640")
    if type(frames) is not int or not 1 <= frames <= 17 or (frames - 1) % 4:
        raise ValueError("Experimental frames must be 4n+1 within 1..17")
    inputs = {"vae": [vae_node_id, 0], "width": width, "height": height,
              "length": frames, "batch_size": 1}
    if image_node_id is not None:
        inputs["start_image"] = [image_node_id, 0]
    return {"class_type": "Wan22ImageToVideoLatent", "inputs": inputs}
