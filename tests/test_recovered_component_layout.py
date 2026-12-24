import pytest
import recovered_component_layout as layout

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    assert layout.assemble_recovered_layout(None, approved=approval)["status"] == "APPROVAL_REQUIRED"

@pytest.mark.parametrize("fault", [None, "outside", "missing_source", "bad_model"])
def test_layout(monkeypatch, tmp_path, fault):
    root = tmp_path / "sandbox"
    root.mkdir()
    monkeypatch.setattr(layout, "SANDBOX", root)
    monkeypatch.setattr(layout, "MODELS", {"test": ("vae/model.bin", 3)})
    components = {}
    for name, leaf in (("source", "ComfyUI"), ("dependencies", "site-packages"), ("models", "models")):
        path = root / name / leaf
        path.mkdir(parents=True)
        components[name] = {"destination": str(path)}
    source = root / "source" / "ComfyUI"
    if fault != "missing_source":
        (source / "main.py").write_text("# fixture")
    native = source / "models"
    native.mkdir()
    (native / "keep.txt").write_text("preserve")
    weight = tmp_path / "weight.bin"
    weight.write_bytes(b"abc")
    link = root / "models" / "models" / "vae" / "model.bin"
    link.parent.mkdir()
    if fault != "bad_model":
        link.symlink_to(weight)
    if fault == "outside":
        components["dependencies"]["destination"] = str(tmp_path)
    report = dict(status="ISOLATED_COMPONENTS_RESTORED", components=components)
    result = layout.assemble_recovered_layout(report, approved=True)
    assert result["layout_ready"] is (fault is None)
    assert result["status"] == ("LAYOUT_REVIEW_REQUIRED" if fault is None else "COMPONENT_PATH_REVIEW_REQUIRED")
    assert result["runtime_compatible"] is False
    assert result["real_generation_enabled"] is False
    assert (native / "keep.txt").read_text() == "preserve"
