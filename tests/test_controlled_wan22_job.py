import hashlib
import json
import pytest
from controlled_wan22_job import prepare_test_job

@pytest.mark.parametrize("approval", [False, None, 1, "true"])
def test_approval(approval):
    result = prepare_test_job("Mountain sunrise", approved=approval)
    assert result["status"] == "APPROVAL_REQUIRED"
    assert "payload" not in result
    assert result["submitted"] is False

@pytest.mark.parametrize("prompt", [None, 123, "", "   ", "a"*4001])
def test_invalid_prompt(prompt):
    result = prepare_test_job(prompt, approved=True)
    assert result["status"] == "INVALID_PROMPT"
    assert "payload" not in result

def test_fixed_graph():
    result = prepare_test_job(" Mountain sunrise ", approved=True)
    assert result["status"] == "TEST_JOB_PREPARED"
    assert result["submitted"] is False
    assert result["real_generation_enabled"] is False
    assert result["paid_api_enabled"] is False
    graph = json.loads(result["payload"])["prompt"]
    assert graph["1"]["inputs"]["unet_name"] == "wan2.2_ti2v_5B_fp16.safetensors"
    assert graph["2"]["inputs"]["clip_name"] == "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
    assert graph["3"]["inputs"]["vae_name"] == "wan2.2_vae.safetensors"
    assert graph["4"]["inputs"]["text"] == "Mountain sunrise"
    assert graph["6"]["inputs"] == dict(vae=["3",0], width=512, height=320, length=17, batch_size=1)
    assert graph["8"]["inputs"]["steps"] == 12
    assert graph["8"]["inputs"]["seed"] == 42
    assert graph["8"]["inputs"]["cfg"] == 5
    assert graph["10"]["inputs"]["fps"] == 24
    assert len(graph) == 11
    assert hashlib.sha256(result["payload"].encode()).hexdigest() == result["payload_sha256"]

def test_digest_stability():
    first = prepare_test_job("sunrise", approved=True)
    assert first == prepare_test_job("sunrise", approved=True)
    assert first["payload_sha256"] != prepare_test_job("sunset", approved=True)["payload_sha256"]
