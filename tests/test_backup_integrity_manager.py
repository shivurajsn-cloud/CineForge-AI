import hashlib
import backup_integrity_manager as manager


def test_valid_archive(tmp_path):
    path = tmp_path / "archive"
    path.write_bytes(b"backup")
    assert manager._verify(tmp_path, "archive", hashlib.sha256(b"backup").hexdigest())


def test_wrong_hash(tmp_path):
    (tmp_path / "archive").write_bytes(b"changed")
    assert not manager._verify(tmp_path, "archive", hashlib.sha256(b"backup").hexdigest())


def test_missing_archive(tmp_path):
    assert not manager._verify(tmp_path, "missing", "0" * 64)


def test_directory_rejected(tmp_path):
    (tmp_path / "archive").mkdir()
    assert not manager._verify(tmp_path, "archive", "0" * 64)


def test_symlink_rejected(tmp_path):
    (tmp_path / "target").write_bytes(b"backup")
    (tmp_path / "archive").symlink_to(tmp_path / "target")
    assert not manager._verify(tmp_path, "archive", hashlib.sha256(b"backup").hexdigest())


def test_read_failure(tmp_path, monkeypatch):
    (tmp_path / "archive").write_bytes(b"backup")
    def denied(*args, **kwargs):
        raise PermissionError("denied")
    monkeypatch.setattr(manager.Path, "open", denied)
    assert not manager._verify(tmp_path, "archive", hashlib.sha256(b"backup").hexdigest())


def test_report_locks(tmp_path, monkeypatch):
    monkeypatch.setattr(manager, "_verify", lambda *args: True)
    result = manager.verify_backups(tmp_path)
    assert result["live_backup_verified"] is True
    assert all(result["backup_checks"].values())
    assert result["read_only"] is True
    for key in ("recovery_allowed", "recovery_executed", "real_generation_enabled"):
        assert result[key] is False


def test_partial_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(manager, "_verify", lambda root, relative, expected: "GitRecovery" not in relative)
    result = manager.verify_backups(tmp_path)
    assert result["backup_checks"] == dict(source=True, dependencies=True, git_bundle=False)
    assert result["live_backup_verified"] is False
