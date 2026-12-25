"""Separate generation entry; never used by the default read-only launcher."""
import runpy
import sys
from pathlib import Path
from controlled_engine_handoff import receive_handoff
from controlled_engine_gate import build_generation_gate

def install_generation_guard(web, config):
    gate = build_generation_gate(web, approved=True, startup_window_seconds=900, require_arm=True, **config)
    original = web.Application.__init__
    def guarded_init(self, *args, **kwargs):
        if args:
            raise ValueError("UNEXPECTED_APPLICATION_ARGUMENTS")
        kwargs["middlewares"] = [gate, *kwargs.get("middlewares", ())]
        original(self, **kwargs)
    web.Application.__init__ = guarded_init

def main():
    if len(sys.argv)!=5 or sys.argv[1]!="--approved-single-generation-start":
        raise SystemExit("APPROVAL_REQUIRED")
    from recovered_component_layout import SANDBOX
    source=Path.cwd()
    packages=Path(sys.argv[2])
    config_path=Path(sys.argv[3])
    for path,name in ((source,"ComfyUI"),(packages,"site-packages"),(config_path,"extra_model_paths.yaml")):
        if path.resolve(strict=True)!=path or path.parent.parent!=SANDBOX or path.name!=name:
            raise SystemExit("UNSAFE_PATH")
    config=receive_handoff(int(sys.argv[4]),approved=True)
    from recovered_runtime_probe import SYSTEM_ROOTS, verify_engine_imports
    for root in SYSTEM_ROOTS:
        system_path = Path(root)
        if system_path.is_dir() and system_path.resolve() == system_path and root not in sys.path:
            sys.path.append(root)
    sys.path.insert(0,str(packages))
    sys.path.insert(0,str(source))
    if verify_engine_imports(packages) is not True:
        raise SystemExit("ENGINE_IMPORT_REVIEW_REQUIRED")
    from aiohttp import web
    install_generation_guard(web,config)
    del config
    sys.argv=[str(source/"main.py"),"--listen","127.0.0.1","--port","8188",
              "--lowvram","--fp32-unet","--fp32-vae","--disable-dynamic-vram",
              "--force-upcast-attention","--disable-all-custom-nodes",
              "--extra-model-paths-config",str(config_path)]
    runpy.run_path(str(source/"main.py"),run_name="__main__")

if __name__=="__main__":
    main()
