
from pathlib import Path
import hashlib
import tarfile
import shutil

ARCHIVE = Path(
    "/content/drive/MyDrive/CineForge-AI/"
    "DependencyRecovery/20261220_101943_2c6faf47/"
    "isolated_packages.tar.gz"
)

EXPECTED_SHA = (
    "979fed5d18ceb2629bd15aea1f45a730925"
    "f659a4c0080a65a145f1d5984c5e6"
)

SANDBOX = Path("/content/cineforge_recovery_tests")

EXPECTED_FILES = 24545
EXPECTED_BYTES = 1357032176


def stream_sha(file):

    digest = hashlib.sha256()

    for chunk in iter(
        lambda: file.read(8 * 1024 * 1024),
        b""
    ):

        digest.update(chunk)

    return digest.hexdigest()


def safe_target(destination, relative):

    target = destination / relative

    for path in (target, *target.parents):

        if path.is_symlink():

            raise ValueError(
                "Symlink path blocked: " + str(path)
            )

    if not target.resolve().is_relative_to(
        destination.resolve()
    ):

        raise ValueError("Unsafe destination")

    return target


def normalize_member(name):

    path = Path(name)

    if (
        path.is_absolute()
        or ".." in path.parts
        or not path.parts
        or path.parts[0] != "site-packages"
    ):

        raise ValueError("Unsafe archive member")

    return Path(*path.parts[1:])


def restore_dependencies(destination, approved=False):

    result = {
        "status": "RECOVERY_BLOCKED",
        "restored": 0,
        "reused": 0,
        "sandbox_only": True,
        "overwrite_allowed": False,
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

        if SANDBOX.is_symlink():

            raise ValueError("Unsafe sandbox")

        safe_target(destination, Path("."))

        if destination.exists() and not destination.is_dir():

            raise ValueError("Destination conflict")

        if not ARCHIVE.is_file() or ARCHIVE.is_symlink():

            raise ValueError("Archive unavailable")

        with ARCHIVE.open("rb") as source:

            if stream_sha(source) != EXPECTED_SHA:

                raise ValueError("Archive integrity failed")

        with tarfile.open(ARCHIVE, "r:gz") as archive:

            members = archive.getmembers()

            files = [m for m in members if m.isfile()]

            if len(files) != EXPECTED_FILES:

                raise ValueError("Unexpected file count")

            if sum(m.size for m in files) != EXPECTED_BYTES:

                raise ValueError("Unexpected archive size")

            planned = []
            seen = set()
            required_bytes = 0

            # Validate every member before writing.
            for member in members:

                if not (
                    member.isfile() or member.isdir()
                ):

                    raise ValueError("Unsafe archive entry")

                relative = normalize_member(member.name)

                target = safe_target(
                    destination, relative
                )

                if target in seen:

                    raise ValueError("Duplicate archive path")

                seen.add(target)

                if member.isdir():

                    if (
                        target.exists()
                        and not target.is_dir()
                    ):

                        raise ValueError("Directory conflict")

                    continue

                if relative == Path("."):

                    raise ValueError("Invalid file path")

                if target.exists():

                    if not target.is_file():

                        raise ValueError("File conflict")

                    if target.stat().st_size != member.size:

                        raise ValueError("Existing size mismatch")

                    with target.open("rb") as current:
                        current_sha = stream_sha(current)

                    with archive.extractfile(member) as saved:
                        saved_sha = stream_sha(saved)

                    if current_sha != saved_sha:

                        raise ValueError("Existing content mismatch")

                    result["reused"] += 1

                else:

                    required_bytes += member.size

                    planned.append((member, relative))

            if shutil.disk_usage(SANDBOX).free < (
                required_bytes + 512 * 1024**2
            ):

                raise ValueError("Insufficient storage")

            destination.mkdir(
                parents=True,
                exist_ok=True
            )

            # Restore missing files exclusively.
            for member, relative in planned:

                target = safe_target(
                    destination, relative
                )

                target.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                with archive.extractfile(member) as source:

                    with target.open("xb") as output:

                        shutil.copyfileobj(source, output)

                if target.stat().st_size != member.size:

                    raise ValueError("Restored size mismatch")

                result["restored"] += 1

            if (
                result["restored"] + result["reused"]
                != EXPECTED_FILES
            ):

                raise ValueError("Incomplete recovery")

        result["status"] = "RECOVERY_COMPLETE"

    except Exception as error:

        result["status"] = "RECOVERY_REVIEW_REQUIRED"
        result["error"] = str(error)

    return result
