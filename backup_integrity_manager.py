"""Read-only verification of the three pinned recovery archives."""
import hashlib
import os
import stat
from pathlib import Path

DEFAULT_ROOT = Path("/content/drive/MyDrive/CineForge-AI")
ARCHIVES = {
    "source": ("SourceRecovery/20261220_101521_fffbccf1/comfyui_source.tar.gz",
               "cf1a7083d2855ad6d548b522116b5bd6c7a9539725534a048bea1d00aed2fe80"),
    "dependencies": ("DependencyRecovery/20261220_101943_2c6faf47/isolated_packages.tar.gz",
                     "979fed5d18ceb2629bd15aea1f45a730925f659a4c0080a65a145f1d5984c5e6"),
    "git_bundle": ("GitRecovery/20261220_120948_41f3aead/comfyui_offline.bundle",
                   "7174be1b044841b0147b745291f02f81165be3ba8c75cacbddd86ed1f7ad2570"),
}


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _verify(root, relative, expected):
    try:
        base = Path(root).resolve(strict=True)
        path = base / relative
        if path.resolve(strict=True) != path:
            return False
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            return False
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            if _identity(os.fstat(stream.fileno())) != _identity(before):
                return False
            for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
                digest.update(chunk)
            if _identity(os.fstat(stream.fileno())) != _identity(before):
                return False
        return (_identity(path.stat()) == _identity(before)
                and digest.hexdigest() == expected)
    except (OSError, ValueError, RuntimeError):
        return False


def verify_backups(root=DEFAULT_ROOT):
    """Return point-in-time evidence only; never authorize recovery."""
    checks = {name: _verify(root, relative, expected)
              for name, (relative, expected) in ARCHIVES.items()}
    return dict(backup_checks=checks, live_backup_verified=all(checks.values()),
                backup_evidence_source="local_sha256", read_only=True,
                recovery_allowed=False, recovery_executed=False,
                real_generation_enabled=False)
