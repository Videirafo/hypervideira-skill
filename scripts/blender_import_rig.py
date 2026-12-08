"""Run only in an independent Blender background process; imports reviewed local GLB."""
import json
import sys
from pathlib import Path

def main():
    import bpy
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=2:raise ValueError("source GLB and new BLEND path required")
    source,output=map(lambda s:Path(s).resolve(),args)
    if source.suffix.lower()!=".glb" or not source.is_file() or source.stat().st_size>64*1024*1024:
        raise ValueError("invalid reviewed GLB")
    if output.suffix.lower()!=".blend" or output.exists() or not output.parent.is_dir():
        raise ValueError("new BLEND required")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(source)):
        raise RuntimeError("import failed")
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    arms=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
    morphs=sum(bool(o.data.shape_keys) for o in meshes)
    if not meshes or not arms or not morphs or not bpy.data.actions:
        raise RuntimeError("missing expected imported skin, morphs or action")
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    print(json.dumps(dict(meshes=len(meshes),armatures=len(arms),morph_meshes=morphs,actions=len(bpy.data.actions),publication_authorized=False)))
if __name__=="__main__":main()
