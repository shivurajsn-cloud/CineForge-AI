
from pathlib import Path
import os
import model_linker

SANDBOX_ROOT = Path(
    "/content/cineforge_recovery_tests"
)

def create_model_links(destination, approved=False):

    if approved is not True:
        raise PermissionError("EXPLICIT_APPROVAL_REQUIRED")

    destination = Path(destination).resolve()

    if (
        destination == SANDBOX_ROOT.resolve()
        or not destination.is_relative_to(
            SANDBOX_ROOT.resolve()
        )
    ):
        raise PermissionError("SANDBOX_DESTINATION_REQUIRED")

    drive = model_linker.DRIVE_MODELS.resolve()

    planned = []

    # Validate every model before creating any links.
    for relative, size in model_linker.EXPECTED_MODELS.items():

        source = drive / relative
        target = destination / relative

        if not source.resolve().is_relative_to(drive):
            raise ValueError("UNSAFE_SOURCE_PATH")

        if not target.parent.resolve().is_relative_to(destination):
            raise ValueError("UNSAFE_TARGET_PATH")

        if not source.is_file():
            raise FileNotFoundError("MODEL_SOURCE_MISSING")

        if source.stat().st_size != size:
            raise ValueError("MODEL_SIZE_MISMATCH")

        if target.is_symlink():

            if (
                target.is_file()
                and target.resolve() == source.resolve()
            ):
                status = "REUSE"

            else:
                raise FileExistsError("MODEL_LINK_CONFLICT")

        elif os.path.lexists(target):

            raise FileExistsError("EXISTING_FILE_CONFLICT")

        else:

            status = "CREATE"

        planned.append((source, target, size, status))

    created = 0
    reused = 0

    for source, target, size, status in planned:

        if status == "CREATE":

            target.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            if not target.parent.resolve().is_relative_to(
                destination
            ):
                raise ValueError("UNSAFE_TARGET_PATH")

            if os.path.lexists(target):
                raise FileExistsError("TARGET_CONFLICT")

            target.symlink_to(source)

            created += 1

        else:

            reused += 1

        if not (
            target.is_symlink()
            and target.resolve() == source.resolve()
            and target.stat().st_size == size
        ):
            raise ValueError("LINK_VERIFICATION_FAILED")

    return {
        "status": "MODEL_LINKS_VERIFIED",
        "created": created,
        "reused": reused,
        "total_models": len(planned),
        "sandbox_only": True,
        "overwrite_allowed": False,
        "model_download_allowed": False,
        "real_generation_enabled": False
    }
