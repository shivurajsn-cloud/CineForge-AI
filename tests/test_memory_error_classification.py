import pytest
import workflow_manager as manager

@pytest.mark.parametrize("kind, detail, expected", [
    ("MemoryError", "", "host_out_of_memory"),
    ("RuntimeError", "DefaultCPUAllocator: allocation failed", "host_out_of_memory"),
    ("RuntimeError", "CUDA_ERROR_OUT_OF_MEMORY", "gpu_out_of_memory"),
    ("RuntimeError", "CUBLAS_STATUS_ALLOC_FAILED", "gpu_out_of_memory"),
    ("RuntimeError", "unrelated error", None),
])
def test_memory_error_classification(monkeypatch, kind, detail, expected):
    def fetch(path):
        assert path == "/history/job1"
        return {"status": "connected", "data": {"job1": {"status": {
            "status_str": "error", "completed": False,
            "messages": [["execution_error", {"exception_type": kind, "exception_message": detail}]]
        }}}}
    monkeypatch.setattr(manager, "fetch_engine", fetch)
    result = manager.job_status("job1")
    assert result.get("error_code") == expected
    if expected:
        assert result["recovery"]["automatic_retry"] is False
    else:
        assert "recovery" not in result
