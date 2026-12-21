
from pathlib import Path
import hashlib
import importlib.util

ROOT = Path(__file__).resolve().parent

BACKUP = Path(
    "/content/drive/MyDrive/CineForge-AI/"
    "StartupManager/startup_9e66cb226153"
)

SANDBOX = Path("/content/cineforge_recovery_tests")

PINNED = {
    "guarded_source_recovery.py":
        "42825201af3c5fd76b27da7f92cc4fac81e50bdfd4a299241464e67a8ff54348",

    "guarded_dependency_recovery.py":
        "1b06af43dadc88e3fd2caa901d2a1b540f956f1e9eaac4075174112107845a24",

    "guarded_app_recovery.py":
        "31070314cb9fceeedaef4d25481ab312d734a0bd36d1bdd7dadda69690551d87",

    "unified_recovery_manager.py":
        "534f31123c56f7d0b68480032132e170943fe784df507a007d906daf933bc7a1"
}

APP_GROUPS = (
    "registry",
    "backend",
    "api",
    "studio",
    "startup_manager"
)


def verify_modules():

    for name, expected in PINNED.items():

        for folder in (ROOT, BACKUP):

            path = folder / name

            if not path.is_file() or path.is_symlink():
                return False

            if hashlib.sha256(
                path.read_bytes()
            ).hexdigest() != expected:
                return False

    return True


def load_verified(name):

    path = ROOT / name

    data = path.read_bytes()

    if hashlib.sha256(data).hexdigest() != PINNED[name]:
        raise ValueError("Module integrity failed")

    spec = importlib.util.spec_from_file_location(
        path.stem,
        path
    )

    module = importlib.util.module_from_spec(spec)

    exec(
        compile(data, str(path), "exec"),
        module.__dict__
    )

    return module


def validate_destination(destination):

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

    return destination


def execute_recovery(
    component,
    destination,
    approved=False
):

    result = {
        "status": "RECOVERY_BLOCKED",
        "component": component,
        "sandbox_only": True,
        "production_recovery_allowed": False,
        "overwrite_allowed": False,
        "restart_allowed": False,
        "real_generation_enabled": False
    }

    if approved is not True:

        result["status"] = "APPROVAL_REQUIRED"
        return result

    try:

        destination = validate_destination(destination)

        if not verify_modules():
            raise ValueError("Recovery module integrity failed")

        if component == "comfyui_source":

            module = load_verified(
                "guarded_source_recovery.py"
            )

            recovery = module.restore_source(
                destination,
                approved=True
            )

        elif component == "python_dependencies":

            module = load_verified(
                "guarded_dependency_recovery.py"
            )

            recovery = module.restore_dependencies(
                destination,
                approved=True
            )

        elif component in APP_GROUPS:

            module = load_verified(
                "guarded_app_recovery.py"
            )

            recovery = module.recover_group(
                component,
                destination,
                approved=True
            )

        else:

            raise ValueError("Unknown recovery component")

        result["recovery"] = recovery

        if recovery.get("status") == "RECOVERY_COMPLETE":

            result["status"] = "RECOVERY_COMPLETE"

        else:

            result["status"] = "RECOVERY_REVIEW_REQUIRED"

    except Exception as error:

        result["status"] = "RECOVERY_REVIEW_REQUIRED"
        result["error"] = str(error)

    return result
