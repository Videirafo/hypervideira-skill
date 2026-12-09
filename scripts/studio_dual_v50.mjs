// Original two-character shot stage with independent viseme targets.
import * as T from "three";
import {buildStage as single} from "./studio_3d_pro.mjs";
export function buildStage(environment="studio",profile=null,direction=null){
 const a=single(environment,{skin:"#D1A083",shirt:"#894D78",pants:"#32374C",hair:"#50332D",hair_style:"long",build:"slim",outfit:"jacket",accent:"#E7C080",fabric:"woven",accessory:"none"},{shot:"wide",acting:"explain"});
 const b=single(environment,{skin:"#BC8C69",shirt:"#287F91",pants:"#25354E",hair:"#38291F",hair_style:"curly",build:"broad",outfit:"jacket",accent:"#BAE2D7",fabric:"woven",accessory:"glasses"},{shot:"wide",acting:"curious"});
 const ar=a.scene.getObjectByName("organic_avatar"),br=b.scene.getObjectByName("organic_avatar");
 if(!ar||!br||a.mouth===b.mouth)throw Error("independent rigs required");
 a.scene.add(br);
 const camera=new T.PerspectiveCamera(40,9/16,.05,60);
 const prop=new T.Mesh(new T.SphereGeometry(.12,32,24),new T.MeshStandardMaterial({color:0xe8be76,roughness:.28,metalness:.35}));
 prop.castShadow=true;a.scene.add(prop);
 const weights={closed:[0,0,0],A:[.95,0,0],E:[.4,.45,0],O:[.18,0,.8],F:[.12,.28,0],neutral:[.14,.1,0]};
 function sample(t,mouth=0,viseme="closed"){
  const speaker=Math.floor(t/5)%2;
  ar.position.x=0;br.position.x=0;ar.rotation.y=0;br.rotation.y=0;
  a.sample(t,0);b.sample(t+.4,0);
  ar.position.x=-.56;br.position.x=.56;
  ar.rotation.y=.12+.045*Math.sin(t*1.3);br.rotation.y=-.12+.045*Math.sin(t*1.1);
  a.mouth.morphTargetInfluences.fill(0);b.mouth.morphTargetInfluences.fill(0);
  const active=speaker===0?a:b;const w=weights[viseme]||weights.closed;
  w.forEach((v,i)=>active.mouth.morphTargetInfluences[i]=v);
  // Authored prop following the active inside wrist, not rigid-body collision physics.
  a.scene.updateMatrixWorld(true);
  const wrist=active.arms[speaker===0?1:0].end.getWorldPosition(new T.Vector3());
  prop.position.copy(wrist).add(new T.Vector3(0,.10,.04));
  const shot=direction?.shot||"wide",dist=shot==="medium"?5.35:6.1,az=shot==="orbit"?.16*Math.sin(t*.4):.07*Math.sin(t*.5);
  camera.position.set(Math.sin(az)*dist,1.28+.06*Math.sin(t*.4),Math.cos(az)*dist);
  camera.lookAt(0,shot==="medium"?1.13:1.00,0);camera.updateMatrixWorld(true);a.scene.updateMatrixWorld(true);
 }
 sample(0);
 return {scene:a.scene,camera,sample,actors:2,arms:a.arms,legs:a.legs,mouth:a.mouth};
}
