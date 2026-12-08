"""CPU-only single-frame Blender smoke for a reviewed imported rig."""
import json
import sys
from pathlib import Path

def main():
    import bpy
    from mathutils import Vector
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=1:raise ValueError("new PNG required")
    output=Path(args[0]).absolute()
    if output.suffix.lower()!=".png" or output.exists() or not output.parent.is_dir():
        raise ValueError("new PNG required")
    scene=bpy.context.scene
    if not any(o.type=="ARMATURE" for o in scene.objects):raise ValueError("expected imported armature")
    # glTF Y-up is converted to Blender Z-up.
    camera=bpy.data.cameras.new("QA camera");obj=bpy.data.objects.new("QA camera",camera)
    scene.collection.objects.link(obj);obj.location=(.35,-3.65,1.22);obj.rotation_euler=(Vector((0,0,1.0))-obj.location).to_track_quat("-Z","Y").to_euler()
    camera.lens=47;scene.camera=obj
    scene.world=bpy.data.worlds.new("QA world");scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.14,.19,.28,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.45
    for name,pos,power,color in (("key",(3,-4,5),350,(1,.86,.73)),("fill",(-3,-2,2.8),180,(.63,.82,1)),("rim",(0,3,4),260,(.8,.9,1))):
        light=bpy.data.lights.new(name,"AREA");light.energy=power;light.color=color;light.shape="DISK";light.size=2.5
        node=bpy.data.objects.new(name,light);scene.collection.objects.link(node);node.location=pos
        node.rotation_euler=(Vector((0,0,1))-node.location).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=8;scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED";scene.render.threads=2
    scene.render.resolution_x=360;scene.render.resolution_y=640;scene.render.resolution_percentage=100
    scene.frame_set(12);scene.render.image_settings.file_format="PNG";scene.render.filepath=str(output)
    bpy.ops.render.render(write_still=True)
    if not output.is_file():raise RuntimeError("PNG missing")
    print(json.dumps(dict(engine="CYCLES_CPU",width=360,height=640,frame=12,publication_authorized=False)))

if __name__=="__main__":main()
