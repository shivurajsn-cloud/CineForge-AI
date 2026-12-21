
from pathlib import Path
import hashlib
import subprocess
import os
import json

SANDBOX = Path("/content/cineforge_recovery_tests")

BUNDLE = Path(
    "/content/drive/MyDrive/CineForge-AI/"
    "GitRecovery/20261220_120948_41f3aead/"
    "comfyui_offline.bundle"
)

MANIFEST = BUNDLE.parent / "git_recovery_manifest.json"

BUNDLE_SHA = (
    "7174be1b044841b0147b745291f02f811"
    "65be3ba8c75cacbddd86ed1f7ad2570"
)

MANIFEST_SHA = (
    "ebfdf251aad883e978c1739e2c5c807a"
    "0f770a4fd93291a3f555911ccda09599"
)

REVISION = (
    "3345662d7ab15b79fad722a618152b8d3d4dc7a7"
)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(8 * 1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


def git(*args):

    env = os.environ.copy()

    env.update({
        "GIT_ALLOW_PROTOCOL": "file",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_LFS_SKIP_SMUDGE": "1"
    })

    result = subprocess.run(
        [
            "/usr/bin/git",
            "-c", "core.hooksPath=/dev/null",
            *map(str, args)
        ],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=300
    )

    return result.stdout.strip()


def verify_backup():

    for path, expected in [
        (BUNDLE, BUNDLE_SHA),
        (MANIFEST, MANIFEST_SHA)
    ]:

        if not path.is_file() or path.is_symlink():
            raise ValueError("Backup unavailable")

        if sha256(path) != expected:
            raise ValueError("Backup integrity failed")

    manifest = json.loads(MANIFEST.read_text())

    if manifest["revision"] != REVISION:
        raise ValueError("Revision mismatch")

    if manifest["size_bytes"] != BUNDLE.stat().st_size:
        raise ValueError("Bundle size mismatch")

    if manifest["sha256"] != BUNDLE_SHA:
        raise ValueError("Manifest checksum mismatch")

    heads = git("bundle", "list-heads", BUNDLE)

    if REVISION + " HEAD" not in heads.splitlines():
        raise ValueError("Bundle revision unavailable")

    return True


def verify_source(destination):

    if not (destination / ".git").is_dir():
        raise ValueError("Git metadata unavailable")

    if git("-C", destination, "rev-parse", "HEAD") != REVISION:
        raise ValueError("Source revision mismatch")

    if git("-C", destination, "status", "--porcelain"):
        raise ValueError("Source is not clean")

    if git(
        "-C", destination,
        "rev-parse", "--is-shallow-repository"
    ) != "false":
        raise ValueError("Incomplete repository")

    git("-C", destination, "fsck", "--full", "--no-dangling")

    for name in [
        "main.py",
        "server.py",
        "execution.py",
        "nodes.py",
        "comfy/model_management.py"
    ]:

        path = destination / name

        if not path.is_file() or path.is_symlink():
            raise ValueError("Source file unavailable")

        compile(path.read_bytes(), str(path), "exec")

    return True


def restore_source(destination, approved=False):

    result = {
        "status": "RECOVERY_BLOCKED",
        "source_restored": False,
        "source_reused": False,
        "sandbox_only": True,
        "overwrite_allowed": False,
        "network_clone_allowed": False,
        "real_generation_enabled": False
    }

    if approved is not True:

        result["status"] = "APPROVAL_REQUIRED"
        return result

    try:

        destination = Path(destination)

        if (
            not destination.is_absolute()
            or ".." in destination.parts
            or destination == SANDBOX
            or not destination.is_relative_to(SANDBOX)
        ):

            raise ValueError("Sandbox destination required")

        for path in (destination, *destination.parents):

            if path.is_symlink():
                raise ValueError("Symlink path blocked")

        verify_backup()

        if destination.exists():

            if not destination.is_dir():
                raise ValueError("Destination conflict")

            verify_source(destination)

            result["source_reused"] = True

        else:

            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            git(
                "clone",
                "--no-checkout",
                BUNDLE,
                destination
            )

            git(
                "-C", destination,
                "checkout", "--detach", REVISION
            )

            verify_source(destination)

            result["source_restored"] = True

        result["status"] = "RECOVERY_COMPLETE"
        result["revision"] = REVISION
        result["destination"] = str(destination)

    except Exception as error:

        result["status"] = "RECOVERY_REVIEW_REQUIRED"
        result["error"] = str(error)

    return result
