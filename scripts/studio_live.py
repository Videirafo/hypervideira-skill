"""Stage a standalone local 3D editor, no server started and no external assets."""
import argparse
import json
from pathlib import Path
import shutil
from .design_to_motion import require

def stage(package,out):
    package=Path(package).resolve(strict=True);out=Path(out).absolute()
    require(not out.exists() and out.parent.is_dir(),"new editor directory required")
    require(json.loads((package/"package.json").read_text())["version"]=="0.180.0","reviewed Three.js required")
    source=Path(__file__).resolve().parent
    out.mkdir()
    for name in ("three.module.js","three.core.js"):shutil.copyfile(package/"build"/name,out/name)
    shutil.copyfile(source/"studio_3d_pro.mjs",out/"scene.mjs")
    shutil.copyfile(source.parent/"examples/studio-live.html",out/"index.html")
    return {"editor":"index.html","remote_dispatch":False,"publication_authorized":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("package",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();print(json.dumps(stage(a.package,a.output)))
if __name__=="__main__":main()
