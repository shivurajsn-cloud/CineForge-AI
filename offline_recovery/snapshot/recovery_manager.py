
from pathlib import Path
import hashlib
import json
import platform
import sys

DRIVE = Path("/content/drive/MyDrive/CineForge-AI")

SOURCE = DRIVE / (
    "SourceRecovery/20261220_101521_fffbccf1"
)

DEPENDENCIES = DRIVE / (
    "DependencyRecovery/20261220_101943_2c6faf47"
)

EXPECTED_REVISION = (
    "3345662d7ab15b79fad722a618152b8d3d4dc7a7"
)

EXPECTED_SOURCE_SHA = (
    "cf1a7083d2855ad6d548b522116b5bd6c"
    "7a9539725534a048bea1d00aed2fe80"
)

EXPECTED_DEP_SHA = (
    "979fed5d18ceb2629bd15aea1f45a7309"
    "25f659a4c0080a65a145f1d5984c5e6"
)

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as f:
        for chunk in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()

def verify_recovery_assets():

    checks = {}

    try:

        source_manifest = json.loads(
            (SOURCE / "source_manifest.json").read_text()
        )

        dep_manifest = json.loads(
            (DEPENDENCIES / "dependency_manifest.json")
            .read_text()
        )

        source_archive = SOURCE / "comfyui_source.tar.gz"
        dep_archive = DEPENDENCIES / "isolated_packages.tar.gz"

        checks["source_exists"] = source_archive.is_file()
        checks["dependency_exists"] = dep_archive.is_file()

        checks["source_revision"] = (
            source_manifest["git_revision"]
            == EXPECTED_REVISION
        )

        checks["source_checksum"] = (
            sha256_file(source_archive)
            == source_manifest["sha256"]
            == EXPECTED_SOURCE_SHA
        )

        checks["dependency_checksum"] = (
            sha256_file(dep_archive)
            == dep_manifest["sha256"]
            == EXPECTED_DEP_SHA
        )

        checks["package_count"] = (
            len(dep_manifest["packages"]) == 27
        )

        checks["python_compatible"] = (
            platform.python_version()
            == dep_manifest["python_version"]
        )

        checks["architecture_compatible"] = (
            platform.machine()
            == dep_manifest["architecture"]
        )

        checks["generation_locked"] = (
            source_manifest["real_generation_enabled"] is False
            and dep_manifest["real_generation_enabled"] is False
        )

    except Exception as error:

        return {
            "verified": False,
            "checks": checks,
            "error": str(error),
            "restore_allowed": False
        }

    verified = len(checks) == 9 and all(checks.values())

    return {
        "verified": verified,
        "checks": checks,
        "restore_allowed": False,
        "recovery_mode": "planning_only",
        "system_dependencies_verified": False,
        "real_generation_enabled": False
    }
