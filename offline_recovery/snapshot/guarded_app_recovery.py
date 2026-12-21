
from pathlib import Path
import hashlib
import json
import shutil

DRIVE = Path("/content/drive/MyDrive/CineForge-AI")

SANDBOX = Path("/content/cineforge_recovery_tests")

GROUPS = {
    "registry": {
        "folder": DRIVE / "Registry"
            / "20261219_133754_18b341",
        "manifest": "registry_manifest.json",
        "count": 3
    },

    "backend": {
        "folder": DRIVE / "Backend"
            / "20261219_135901_2e12dc74",
        "manifest": "manifest.json",
        "count": 9
    },

    "api": {
        "folder": DRIVE / "API"
            / "api_0057357bba9e",
        "manifest": "api_manifest.json",
        "count": 7
    },

    "studio": {
        "folder": DRIVE / "Studio"
            / "studio_3fa0506c8ebe",
        "manifest": "studio_manifest.json",
        "count": 12
    },

    "startup_manager": {
        "folder": DRIVE / "StartupCheckpoints"
            / "StartupManager_20261220_115027_9dc0f4a5",
        "manifest": "checkpoint_manifest.json",
        "count": 21
    }
}

def sha256(data):

    return hashlib.sha256(data).hexdigest()

def verified_group(group):

    if group not in GROUPS:
        raise ValueError("Unknown recovery group")

    config = GROUPS[group]

    folder = config["folder"]

    manifest_path = folder / config["manifest"]

    if (
        not manifest_path.is_file()
        or manifest_path.is_symlink()
    ):
        raise RuntimeError("Invalid manifest")

    manifest_data = manifest_path.read_bytes()

    if group == "startup_manager":

        expected = (
            "144a0d52affb57429b12f61ae67b835164"
            "762899048abae547a032b6c597c982"
        )

        if sha256(manifest_data) != expected:
            raise RuntimeError("Checkpoint mismatch")

    manifest = json.loads(manifest_data)

    if len(manifest) != config["count"]:
        raise RuntimeError("Manifest count mismatch")

    files = {}

    for item in manifest:

        name = item["file"]

        if (
            Path(name).name != name
            or name in ("", ".", "..")
            or name in files
            or name == config["manifest"]
        ):
            raise RuntimeError("Unsafe manifest entry")

        path = folder / name

        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Invalid backup file")

        data = path.read_bytes()

        if len(data) != item["size_bytes"]:
            raise RuntimeError("File size mismatch")

        if sha256(data) != item["sha256"]:
            raise RuntimeError("Checksum mismatch")

        files[name] = data

    files[config["manifest"]] = manifest_data

    return files

def recover_group(group, destination, approved=False):

    result = {
        "status": "RECOVERY_BLOCKED",
        "group": group,
        "restored": [],
        "reused": [],
        "sandbox_only": True,
        "production_recovery_allowed": False,
        "overwrite_allowed": False,
        "real_generation_enabled": False
    }

    if approved is not True:

        result["status"] = "APPROVAL_REQUIRED"

        return result

    try:

        destination = Path(destination)

        root = SANDBOX.resolve()

        resolved = destination.resolve()

        if (
            resolved == root
            or not resolved.is_relative_to(root)
        ):
            raise RuntimeError("Sandbox required")

        for parent in [
            destination, *destination.parents
        ]:

            if parent.is_symlink():
                raise RuntimeError("Symlink blocked")

        if (
            destination.exists()
            and not destination.is_dir()
        ):
            raise RuntimeError("Destination conflict")

        files = verified_group(group)

        missing = []

        # Complete preflight before writing
        for name, data in files.items():

            target = destination / name

            if target.is_symlink():
                raise RuntimeError("Target symlink")

            if target.exists():

                if not target.is_file():
                    raise RuntimeError("Target conflict")

                if target.read_bytes() != data:
                    raise RuntimeError(
                        "Existing file mismatch: " + name
                    )

                result["reused"].append(name)

            else:

                missing.append(name)

        required = sum(
            len(files[name])
            for name in missing
        )

        if shutil.disk_usage(root).free < required:
            raise RuntimeError("Insufficient disk")

        destination.mkdir(
            parents=True,
            exist_ok=True
        )

        # Exclusive creation prevents overwrites
        for name in missing:

            target = destination / name

            with target.open("xb") as file:
                file.write(files[name])

            if target.read_bytes() != files[name]:
                raise RuntimeError("Write verification failed")

            result["restored"].append(name)

        # Final verification
        for name, data in files.items():

            if (destination / name).read_bytes() != data:
                raise RuntimeError("Final verification failed")

        result["status"] = "RECOVERY_COMPLETE"

        return result

    except Exception as error:

        result["status"] = "RECOVERY_REVIEW_REQUIRED"
        result["error"] = str(error)

        return result
