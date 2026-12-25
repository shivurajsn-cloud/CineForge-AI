"""Explicit guarded engine entry. Invoke only from an approved isolated launcher."""
import runpy
import sys
from pathlib import Path

ALLOWED = frozenset(("/system_stats", "/object_info", "/queue"))

def install_guard(web):
    original = web.Application.__init__
    @web.middleware
    async def guard(request, handler):
        if request.method != "GET" or request.path not in ALLOWED:
            return web.json_response({"error": "ENGINE_ACCESS_LOCKED"}, status=403)
        return await handler(request)
    def guarded_init(self, *args, **kwargs):
        if args:
            raise ValueError("UNEXPECTED_APPLICATION_ARGUMENTS")
        kwargs["middlewares"] = [guard, *kwargs.get("middlewares", ())]
        original(self, **kwargs)
    web.Application.__init__ = guarded_init

def main():
    if len(sys.argv) != 4 or sys.argv[1] != "--approved-isolated-start":
        raise SystemExit("APPROVAL_REQUIRED")
    from recovered_component_layout import SANDBOX
    source = Path.cwd()
    packages = Path(sys.argv[2])
    config = Path(sys.argv[3])
    for path, name in ((source, "ComfyUI"), (packages, "site-packages"), (config, "extra_model_paths.yaml")):
        if path.resolve(strict=True) != path or path.parent.parent != SANDBOX or path.name != name:
            raise SystemExit("UNSAFE_PATH")
    from recovered_runtime_probe import SYSTEM_ROOTS, verify_engine_imports
    for root in SYSTEM_ROOTS:
        system_path = Path(root)
        if system_path.is_dir() and system_path.resolve() == system_path and root not in sys.path:
            sys.path.append(root)
    sys.path.insert(0, str(packages))
    sys.path.insert(0, str(source))
    if verify_engine_imports(packages) is not True:
        raise SystemExit("ENGINE_IMPORT_REVIEW_REQUIRED")
    from aiohttp import web
    install_guard(web)
    sys.argv = [str(source / "main.py"), "--listen", "127.0.0.1", "--port", "8188",
                "--lowvram", "--fp32-unet", "--fp32-vae", "--disable-dynamic-vram",
                "--force-upcast-attention", "--disable-all-custom-nodes",
                "--extra-model-paths-config", str(config)]
    runpy.run_path(str(source / "main.py"), run_name="__main__")

if __name__ == "__main__":
    main()
