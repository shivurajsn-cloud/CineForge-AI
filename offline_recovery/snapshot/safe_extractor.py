
from pathlib import Path
import hashlib
import tarfile
import shutil

def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as f:

        for chunk in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()

def safe_extract(
    archive,
    destination,
    expected_sha256,
    approved=False,
    max_bytes=2 * 1024**3
):

    if approved is not True:
        raise PermissionError("EXPLICIT_APPROVAL_REQUIRED")

    archive = Path(archive).resolve()
    destination = Path(destination)

    if destination.exists() or destination.is_symlink():
        raise FileExistsError("DESTINATION_ALREADY_EXISTS")

    destination = destination.resolve()

    sandbox_root = Path(
        "/content/cineforge_recovery_tests"
    ).resolve()

    if (
        destination == sandbox_root
        or not destination.is_relative_to(sandbox_root)
    ):
        raise PermissionError("SANDBOX_DESTINATION_REQUIRED")

    if sha256_file(archive) != expected_sha256:
        raise ValueError("ARCHIVE_CHECKSUM_MISMATCH")

    files = 0
    directories = 0
    restored_bytes = 0

    with tarfile.open(archive, "r:gz") as tar:

        members = tar.getmembers()
        seen = set()
        total_bytes = 0

        for member in members:

            relative = Path(member.name)

            if (
                relative.is_absolute()
                or ".." in relative.parts
                or not relative.parts
            ):
                raise ValueError("UNSAFE_ARCHIVE_PATH")

            if not (
                member.isfile() or member.isdir()
            ):
                raise ValueError("UNSUPPORTED_ARCHIVE_ENTRY")

            target = (
                destination / relative
            ).resolve()

            if not target.is_relative_to(destination):
                raise ValueError("PATH_ESCAPE_DETECTED")

            if target in seen:
                raise ValueError("DUPLICATE_ARCHIVE_PATH")

            seen.add(target)

            if member.isfile():
                total_bytes += member.size

        if total_bytes > max_bytes:
            raise ValueError("ARCHIVE_SIZE_LIMIT_EXCEEDED")

        if shutil.disk_usage("/content").free < total_bytes:
            raise OSError("INSUFFICIENT_DISK_SPACE")

        destination.mkdir(
            parents=True,
            exist_ok=False
        )

        for member in members:

            target = destination / member.name

            if member.isdir():

                target.mkdir(
                    parents=True,
                    exist_ok=True
                )

                directories += 1

            else:

                target.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                digest = hashlib.sha256()

                with tar.extractfile(member) as src:

                    with target.open("xb") as dst:

                        for chunk in iter(
                            lambda: src.read(1024 * 1024),
                            b""
                        ):
                            dst.write(chunk)
                            digest.update(chunk)

                if target.stat().st_size != member.size:
                    raise ValueError("FILE_SIZE_MISMATCH")

                if sha256_file(target) != digest.hexdigest():
                    raise ValueError("FILE_CHECKSUM_MISMATCH")

                files += 1
                restored_bytes += member.size

    return {
        "status": "EXTRACTION_VERIFIED",
        "destination": str(destination),
        "files": files,
        "directories": directories,
        "restored_bytes": restored_bytes,
        "sandbox_only": True,
        "generation_enabled": False
    }
