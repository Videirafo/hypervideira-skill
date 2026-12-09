"""Research-only multiview shape generation, explicit local GPU and reference gates."""
import argparse,json,hashlib,shutil
from pathlib import Path
from .intelligence_lab_v16 import require,sha,write_json
def preflight():
    import torch
    if not torch.cuda.is_available():return {"cuda":False,"ready":False,"reason":"NO_CUDA"}
    free,total=torch.cuda.mem_get_info()
    return {"cuda":True,"gpu":torch.cuda.get_device_name(),"free_bytes":free,"total_bytes":total,"ready":free>=7*1024**3,"reason":"OK" if free>=7*1024**3 else "INSUFFICIENT_FREE_VRAM"}
def views(root):
    from PIL import Image
    root=Path(root).resolve(strict=True);result={}
    for name in ("front","left","back"):
        path=root/(name+".png");require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=20*1024**2,"missing or invalid "+name)
        with Image.open(path) as im:
            require(im.format=="PNG" and 64<=im.width<=2048 and 64<=im.height<=2048,"PNG size")
            im.verify()
        result[name]=path
    require(len({sha(p) for p in result.values()})==3,"duplicate views")
    return result
def run(root,out,model,approved=False):
    require(approved is True,"review license and public research source first")
    source=views(root);report=preflight();require(report["ready"],str(report))
    out=Path(out);require(not out.exists() and out.suffix==".glb" and not out.with_suffix(".json").exists(),"new GLB required")
    model=Path(model).resolve(strict=True);require(model.is_dir() and (model/"hunyuan3d-dit-v2-mv").is_dir(),"local pinned model snapshot required")
    import os,torch,trimesh
    os.environ["HF_HUB_OFFLINE"]="1"
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
    pipe=Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(str(model),subfolder="hunyuan3d-dit-v2-mv",use_safetensors=True,device="cuda")
    mesh=pipe(image={k:str(v) for k,v in source.items()},num_inference_steps=30,octree_resolution=380,num_chunks=20000,generator=torch.manual_seed(12345),output_type="trimesh")[0]
    require(isinstance(mesh,trimesh.Trimesh) and len(mesh.vertices)>100 and len(mesh.faces)>100,"mesh failed")
    mesh.export(str(out))
    write_json(out.with_suffix(".json"),{"schema":"videira.multiview-research/1","model":"tencent/Hunyuan3D-2mv","gpu":report,"views":{k:sha(v) for k,v in source.items()},"mesh_sha256":sha(out),"vertices":len(mesh.vertices),"faces":len(mesh.faces),"watertight":bool(mesh.is_watertight),"texture":False,"rigged":False,"likeness_verified":False,"publication_authorized":False})
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["preflight","run"]);p.add_argument("--views");p.add_argument("--model");p.add_argument("--output");p.add_argument("--approve-research",action="store_true");a=p.parse_args()
    if a.mode=="preflight":print(json.dumps(preflight()))
    else:run(a.views,a.output,a.model,a.approve_research)
if __name__=="__main__":main()
