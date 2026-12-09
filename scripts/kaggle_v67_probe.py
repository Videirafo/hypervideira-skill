"""Kaggle-only public synthetic multiview research. No client assets or paid endpoints."""
import sys,subprocess,json,hashlib,os
from pathlib import Path
import importlib.util
import torch
from PIL import Image,ImageDraw
assert torch.cuda.is_available(),"CUDA required"
free,total=torch.cuda.mem_get_info()
assert free>=7*1024**3,"Insufficient free VRAM"
root=Path("/kaggle/working/videira-v67")
root.mkdir(exist_ok=True)
source=Path("/kaggle/temp/videira-hunyuan")
source.parent.mkdir(exist_ok=True)
rev="f8db63096c8282cb27354314d896feba5ba6ff8a"
def cmd(args,timeout=300):
    subprocess.run(args,check=True,timeout=timeout)
def receipt(state,**more):
    (root/"status.json").write_text(json.dumps({"state":state,"publication_authorized":False,**more},indent=2),encoding="utf-8")
    print(state,flush=True)
receipt("GPU_PASS",gpu=torch.cuda.get_device_name(),free_bytes=free,source_revision=rev)
if not source.exists():
    cmd(["git","clone","--filter=blob:none","--no-checkout","https://github.com/Tencent-Hunyuan/Hunyuan3D-2.git",str(source)])
cmd(["git","-C",str(source),"checkout","--detach",rev])
# Install only missing packages; retain the working Kaggle CUDA/PyTorch stack.
packages={"omegaconf":"omegaconf","pymeshlab":"pymeshlab","pygltflib":"pygltflib","xatlas":"xatlas","rembg":"rembg","onnxruntime":"onnxruntime","einops":"einops","trimesh":"trimesh","diffusers":"diffusers","transformers":"transformers","cv2":"opencv-python-headless","skimage":"scikit-image","accelerate":"accelerate"}
missing=[pkg for mod,pkg in packages.items() if importlib.util.find_spec(mod) is None]
if missing:cmd([sys.executable,"-m","pip","install","--disable-pip-version-check","--quiet",*missing],300)
sys.path.insert(0,str(source))
from huggingface_hub import HfApi,snapshot_download
model="tencent/Hunyuan3D-2mv"
revision=HfApi().model_info(model).sha
receipt("DOWNLOAD_MODEL",model=model,revision=revision,source_revision=rev)
snapshot=snapshot_download(model,revision=revision,allow_patterns=["LICENSE*","NOTICE*","hunyuan3d-dit-v2-mv/*"],cache_dir="/kaggle/temp/videira-hf")
# Three original orthographic-style test illustrations of a nonhuman prop.
views={}
for view in ("front","left","back"):
    im=Image.new("RGBA",(512,512),(255,255,255,0));d=ImageDraw.Draw(im)
    half=92 if view=="left" else 133
    d.rounded_rectangle((256-half,75,256+half,250),radius=35,fill=(67,135,179,255),outline=(25,54,78,255),width=5)
    d.rounded_rectangle((256-half+10,266,256+half-10,398),radius=26,fill=(85,158,192,255),outline=(25,54,78,255),width=5)
    for x in ((216,296) if view!="left" else (256,)):
        d.rounded_rectangle((x-26,398,x+26,451),radius=12,fill=(38,62,83,255))
    if view=="front":
        for x in (205,307):d.ellipse((x-20,136,x+20,176),fill=(15,32,49,255))
        d.rounded_rectangle((226,202,286,214),radius=5,fill=(15,32,49,255))
    elif view=="back":
        for y in range(135,210,15):d.rectangle((218,y,294,y+5),fill=(28,70,99,255))
    else:d.ellipse((219,128,293,202),fill=(46,85,108,255))
    file=root/(view+".png");im.save(file);views[view]=str(file)
receipt("INFERENCE_START",model=model,revision=revision,source_revision=rev)
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
import trimesh
pipeline=Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(snapshot,subfolder="hunyuan3d-dit-v2-mv",use_safetensors=True,device="cuda")
mesh=pipeline(image=views,num_inference_steps=30,octree_resolution=256,num_chunks=12000,generator=torch.manual_seed(12345),output_type="trimesh")[0]
assert isinstance(mesh,trimesh.Trimesh) and len(mesh.vertices)>100 and len(mesh.faces)>100
out=root/"neural-v67.glb";mesh.export(str(out))
loaded=trimesh.load(str(out),force="mesh")
assert len(loaded.vertices)>100 and len(loaded.faces)>100
receipt("NEURAL_MESH_PASS",model=model,revision=revision,source_revision=rev,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),vertices=len(loaded.vertices),faces=len(loaded.faces),watertight=bool(loaded.is_watertight),texture=False,rigged=False)
