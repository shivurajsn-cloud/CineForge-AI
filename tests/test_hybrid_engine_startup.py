import sys
from types import SimpleNamespace
import pytest
import recovered_component_layout as layout
import recovered_runtime_probe as probe
import recovered_guarded_engine_entry as readonly
import controlled_generation_engine_entry as generation

@pytest.mark.parametrize("module,mode",[
    (readonly,"--approved-isolated-start"),
    (generation,"--approved-single-generation-start"),
])
def test_hybrid_startup(monkeypatch,tmp_path,module,mode):
    root=tmp_path/"sandbox"
    source=root/"source"/"ComfyUI"
    packages=root/"deps"/"site-packages"
    config=root/"config"/"extra_model_paths.yaml"
    system=tmp_path/"system"
    outside=tmp_path/"outside"
    for path in (source,packages,config.parent,system,outside):
        path.mkdir(parents=True)
    config.write_text("{}")
    alias=tmp_path/"alias"
    alias.symlink_to(outside,target_is_directory=True)
    monkeypatch.setattr(layout,"SANDBOX",root)
    monkeypatch.setattr(probe,"SYSTEM_ROOTS",(str(system),str(alias),str(tmp_path/"missing")))
    monkeypatch.chdir(source)
    monkeypatch.setattr(sys,"path",list(sys.path))
    args=["entry",mode,str(packages),str(config)]
    if module is generation:
        args.append("4")
        monkeypatch.setattr(module,"receive_handoff",lambda *a,**k:{})
        monkeypatch.setattr(module,"install_generation_guard",lambda *a:None)
    else:
        monkeypatch.setattr(module,"install_guard",lambda *a:None)
    monkeypatch.setattr(sys,"argv",args)
    monkeypatch.setitem(sys.modules,"aiohttp",SimpleNamespace(web=object()))
    verified=[]
    def verify(path):
        assert path==packages
        assert sys.path[:2]==[str(source),str(packages)]
        verified.append(path)
        return True
    monkeypatch.setattr(probe,"verify_engine_imports",verify)
    calls=[]
    def run(path,run_name):
        assert verified==[packages]
        calls.append(path)
        assert sys.path[:2]==[str(source),str(packages)]
        assert str(system) in sys.path
        assert str(alias) not in sys.path
        assert str(tmp_path/"missing") not in sys.path
        assert sys.argv[sys.argv.index("--listen")+1]=="127.0.0.1"
        assert "--disable-all-custom-nodes" in sys.argv
    monkeypatch.setattr(module.runpy,"run_path",run)
    module.main()
    assert calls==[str(source/"main.py")]
