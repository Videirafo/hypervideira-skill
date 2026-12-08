// Run from a private, pinned Three.js installation; copy studio_3d.mjs beside this file.
import * as T from "three";
import {GLTFExporter} from "three/addons/exporters/GLTFExporter.js";
import {writeFile} from "node:fs/promises";
import {buildStage} from "./studio_3d.mjs";
globalThis.FileReader=class{
 readAsArrayBuffer(blob){blob.arrayBuffer().then(v=>{this.result=v;this.onloadend?.()})}
 readAsDataURL(blob){blob.arrayBuffer().then(v=>{this.result="data:"+blob.type+";base64,"+Buffer.from(v).toString("base64");this.onloadend?.()})}
};
const [out,environment="studio"]=process.argv.slice(2);
if(!out||!out.endsWith(".glb"))throw Error("new GLB output required");
const stage=buildStage(environment),times=Array.from({length:21},(_,i)=>i/10);
const bones=[...stage.arms,...stage.legs].flatMap(l=>[l.shoulder,l.elbow]);
const rotations=bones.map(()=>[]),morph=[];
for(const time of times){stage.sample(time,.5+.4*Math.sin(time*7));bones.forEach((b,i)=>rotations[i].push(...b.quaternion.toArray()));morph.push(...stage.mouth.morphTargetInfluences)}
const tracks=bones.map((b,i)=>new T.QuaternionKeyframeTrack(b.uuid+".quaternion",times,rotations[i]));
tracks.push(new T.NumberKeyframeTrack(stage.mouth.uuid+".morphTargetInfluences",times,morph));
const clip=new T.AnimationClip("acting",2,tracks);
stage.sample(0,0);stage.scene.updateMatrixWorld(true);
const glb=await new GLTFExporter().parseAsync(stage.scene,{binary:true,animations:[clip],onlyVisible:true});
await writeFile(out,Buffer.from(glb),{flag:"wx"});
console.log(JSON.stringify({bytes:glb.byteLength,skin_bones:bones.length,morph_targets:stage.mouth.morphTargetInfluences.length,clip:"acting"}));
