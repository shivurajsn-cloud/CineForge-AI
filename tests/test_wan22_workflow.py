import pytest
from wan22_workflow import build_wan22_workflow
from generation_queue import load_workflow

def graph(**kwargs):
    args = dict(unet="test_unet.safetensors", clip="test_clip.safetensors",
                vae="test_vae.safetensors", prompt="Mountain valley")
    args.update(kwargs)
    return build_wan22_workflow(**args)

@pytest.mark.parametrize("image", [None, "reference.png"])
def test_graph_links(image):
    g = graph(image=image)
    assert len(g) == (12 if image else 11)
    for node in g.values():
        for value in node["inputs"].values():
            if isinstance(value, list):
                assert value[0] in g
                assert value[1] == 0
    assert g["6"]["inputs"]["vae"] == ["3", 0]
    assert g["8"]["inputs"]["latent_image"] == ["6", 0]
    assert g["9"]["inputs"]["samples"] == ["8", 0]
    assert g["11"]["inputs"]["video"] == ["10", 0]
    assert g["2"]["inputs"]["device"] == "cpu"
    assert g["4"]["inputs"]["text"] == "Mountain valley"
    if image:
        assert g["6"]["inputs"]["start_image"] == ["12", 0]
        assert g["12"]["inputs"]["image"] == image
    else:
        assert "start_image" not in g["6"]["inputs"]

@pytest.mark.parametrize("kwargs", [
    {"unet": "../model.safetensors"}, {"clip": "bad.pt"},
    {"vae": "folder/model.safetensors"}, {"prompt": " "},
    {"prompt": "x" * 4001}, {"image": "../reference.png"},
    {"image": "reference.jpg"},
])
def test_invalid_inputs(kwargs):
    with pytest.raises(ValueError):
        graph(**kwargs)

def test_isolation():
    g = graph()
    g["6"]["inputs"]["width"] = 999
    assert graph()["6"]["inputs"]["width"] == 512
    assert load_workflow("wan-2.2") is None
    assert load_workflow("wan-2.1") is not None

@pytest.mark.parametrize("image", [None, "reference.png"])
def test_sampler_matches_reference(image):
    g = graph(image=image)
    assert g["7"]["inputs"]["shift"] == 8
    sampler = g["8"]["inputs"]
    assert (sampler["sampler_name"], sampler["scheduler"], sampler["cfg"], sampler["denoise"]) == ("uni_pc", "simple", 5, 1)
    assert sampler["steps"] == 12
    assert g["10"]["inputs"]["fps"] == 24
