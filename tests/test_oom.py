import pytest
import workflow_manager as w

@pytest.mark.parametrize("kind,detail,oom", [
    ("torch.OutOfMemoryError", "", True),
    ("RuntimeError", "CUDA out of memory", True),
    ("RuntimeError", "invalid input", False),
])
def test_oom(monkeypatch,kind,detail,oom):
    monkeypatch.setattr(w,"fetch_engine",lambda path: {"status":"connected","data":{"job":{"status":{"status_str":"error","completed":False,"messages":[["execution_error",{"exception_type":kind,"exception_message":detail}]]}}}})
    result = w.job_status("job")
    assert (result.get("error_code") == "gpu_out_of_memory") == oom
    if oom:
        assert result["recovery"]["automatic_retry"] is False
