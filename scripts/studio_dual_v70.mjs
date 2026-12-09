import * as T from "three";
import {buildStage as base} from "./studio_dual_v60.mjs";
import {attachFace,CHANNELS} from "./face52_v70.mjs";
import {clothAt,projectSphere} from "./cloth_v70.mjs";
export function buildStage(environment="studio",profile=null,direction=null){
 const stage=base(environment,profile,direction);
 const actors=stage.scene.children.filter(x=>x.name==="organic_avatar");
 if(actors.length!==2)throw Error("two independent actors required");
 const rigs=actors.map(root=>{
  let mouth;root.traverse(o=>{if(o.isMesh&&o.geometry?.morphAttributes?.position?.length===6)mouth=o});
  if(!mouth)throw Error("mouth unavailable");
  const rig=attachFace(mouth.parent,mouth);
  // More detailed textile surface, still stylized.
  const mesh=new T.Mesh(new T.BufferGeometry(),new T.MeshStandardMaterial({color:0xb69562,roughness:.88,metalness:0,side:T.DoubleSide}));
  const initial=clothAt(0);mesh.geometry.setAttribute("position",new T.Float32BufferAttribute(initial.points.flat(),3));
  const idx=[];for(let y=0;y<8;y++)for(let x=0;x<6;x++){const i=y*7+x;idx.push(i,i+7,i+1,i+1,i+7,i+8)}
  mesh.geometry.setIndex(idx);mesh.geometry.computeVertexNormals();mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);
  return {root,rig,cloth:mesh};
 });
 const original=stage.sample;const state={channels:CHANNELS.length,actors:2,clothNodes:63,contacts:0,maxStretch:1};
 stage.sample=(t,mouth,viseme)=>{
  original(t,mouth,viseme);
  const active=Math.floor(t/5)%2;
  rigs.forEach((a,i)=>{
   const values={browInnerUp:.18+.1*Math.sin(t*2+i),cheekSquintLeft:.10,cheekSquintRight:.10};
   if(i===active){if(viseme==="A")values.jawOpen=.65;else if(viseme==="O")values.mouthPucker=.6;else if(viseme==="E"){values.mouthStretchLeft=.35;values.mouthStretchRight=.35}else if(viseme==="F")values.mouthRollLower=.35;else if(viseme==="closed")values.mouthClose=.4}
   else {values.mouthSmileLeft=.15;values.mouthSmileRight=.15}
   a.rig.apply(values);
   const result=clothAt(t,[{center:[0,1.12,.02],radius:.24}]);
   const pos=a.cloth.geometry.attributes.position;result.points.forEach((p,j)=>pos.setXYZ(j,...p));pos.needsUpdate=true;a.cloth.geometry.computeVertexNormals();
   state.contacts+=result.collisions;state.maxStretch=Math.max(state.maxStretch,result.maxStretch);
  });
  stage.scene.updateMatrixWorld(true);
 };
 stage.sample(0,0,"closed");
 return {...stage,rigs,state};
}
