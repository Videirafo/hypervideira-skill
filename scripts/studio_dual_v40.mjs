// Original dual actor stage, separate skinned rigs and morph targets.
import * as T from "three";
import {buildStage as single} from "./studio_3d_pro.mjs";
export function buildStage(environment="studio",profile=null,direction=null){
 const a=single(environment,{skin:"#D1A083",shirt:"#894D78",pants:"#32374C",hair:"#50332D",hair_style:"long",build:"slim",outfit:"jacket",accent:"#E7C080",fabric:"woven",accessory:"none"},{shot:"wide",acting:"explain"});
 const b=single(environment,profile,{shot:"wide",acting:"curious"});
 const ar=a.scene.getObjectByName("organic_avatar"),br=b.scene.getObjectByName("organic_avatar");
 if(!ar||!br||a.arms[0].shoulder===b.arms[0].shoulder||a.mouth===b.mouth)throw Error("independent rigs required");
 a.scene.add(br);
 const camera=new T.PerspectiveCamera(40,9/16,.05,60);
 function sample(t,mouth=0){
  const speaker=Math.floor(t/5)%2;
  ar.position.x=0;br.position.x=0;ar.rotation.y=0;br.rotation.y=0;
  a.sample(t,speaker===0?mouth:0);b.sample(t+.4,speaker===1?mouth:0);
  ar.position.x=-.56;br.position.x=.56;
  ar.rotation.y=.16+.045*Math.sin(t*1.3);br.rotation.y=-.16+.045*Math.sin(t*1.1);
  // Smooth camera motion, no hard cuts during shot.
  const az=.12*Math.sin(t*.45),dist=6.0+.18*Math.cos(t*.65);
  camera.position.set(Math.sin(az)*dist,1.28+.07*Math.sin(t*.4),Math.cos(az)*dist);
  camera.lookAt(0,.98,0);camera.updateMatrixWorld(true);a.scene.updateMatrixWorld(true);
 }
 sample(0);
 return {scene:a.scene,camera,sample,arms:a.arms,legs:a.legs,mouth:a.mouth,actors:2};
}