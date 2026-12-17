import pytest
from wan22_latent import build_wan22_latent

def test_text_latent():
    assert build_wan22_latent("3") == {
        "class_type": "Wan22ImageToVideoLatent",
        "inputs": {"vae": ["3", 0], "width": 512, "height": 320,
                   "length": 17, "batch_size": 1},
    }

def test_image_latent():
    node = build_wan22_latent("3", "12", width=640, height=384, frames=9)
    assert node["inputs"]["start_image"] == ["12", 0]
    assert node["inputs"]["length"] == 9
    assert "start_image" not in build_wan22_latent("3")["inputs"]

@pytest.mark.parametrize("kwargs", [
    {"vae_node_id": None}, {"vae_node_id": 3}, {"vae_node_id": "../3"},
    {"image_node_id": "bad"}, {"width": 513}, {"height": 0},
    {"width": 672}, {"height": True}, {"frames": 18}, {"frames": 5.0},
    {"frames": 0}, {"frames": 16},
])
def test_invalid_inputs(kwargs):
    args = {"vae_node_id": "3"}
    args.update(kwargs)
    with pytest.raises(ValueError):
        build_wan22_latent(**args)
