// Original procedural 3D stage with continuous skinning and facial morphs.
import * as T from "three";
const DOWN=new T.Vector3(0,-1,0);
const mat=(color,roughness=.7,metalness=0)=>new T.MeshStandardMaterial({color,roughness,metalness});
export function solveIK(root,target,upper,lower,pole){
  if(!(upper>0&&lower>0))throw Error("invalid limb lengths");
  const delta=target.clone().sub(root),d=delta.length();
  const dir=d>1e-7?delta.multiplyScalar(1/d):new T.Vector3(0,-1,0);
  let perpendicular=pole.clone().sub(root);perpendicular.addScaledVector(dir,-perpendicular.dot(dir));
  if(perpendicular.lengthSq()<1e-8){perpendicular=new T.Vector3(1,0,0);if(Math.abs(dir.x)>.9)perpendicular.set(0,0,1);perpendicular.addScaledVector(dir,-perpendicular.dot(dir))}
  perpendicular.normalize();
  const reach=T.MathUtils.clamp(d,Math.abs(upper-lower)+1e-6,upper+lower-1e-6);
  const along=(upper*upper-lower*lower+reach*reach)/(2*reach);
  const elbow=root.clone().addScaledVector(dir,along).addScaledVector(perpendicular,Math.sqrt(Math.max(0,upper*upper-along*along)));
  const end=root.clone().addScaledVector(dir,reach);
  return {elbow,end,clamped:Math.abs(reach-d)>1e-5};
}
function mesh(parent,geometry,material,pos){
 const m=new T.Mesh(geometry,material);m.position.set(...pos);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m;
}
function sphere(parent,r,material,pos,scale=[1,1,1]){
 const m=mesh(parent,new T.SphereGeometry(r,24,16),material,pos);m.scale.set(...scale);return m;
}
function limb(parent,position,material,radius,length){
 const holder=new T.Group();holder.position.set(...position);parent.add(holder);
 const geometry=new T.CapsuleGeometry(radius,length-2*radius,8,16);geometry.translate(0,-length/2,0);
 const p=geometry.attributes.position,indices=[],weights=[];
 for(let i=0;i<p.count;i++){
   const u=T.MathUtils.smoothstep(-p.getY(i),length*.36,length*.64);
   indices.push(0,1,0,0);weights.push(1-u,u,0,0);
 }
 geometry.setAttribute("skinIndex",new T.Uint16BufferAttribute(indices,4));
 geometry.setAttribute("skinWeight",new T.Float32BufferAttribute(weights,4));
 const sleeve=new T.SkinnedMesh(geometry,material);holder.add(sleeve);
 const shoulder=new T.Bone(),elbow=new T.Bone();elbow.position.y=-length/2;shoulder.add(elbow);sleeve.add(shoulder);
 sleeve.bind(new T.Skeleton([shoulder,elbow]));sleeve.castShadow=true;sleeve.receiveShadow=true;sleeve.frustumCulled=false;
 const end=new T.Group();end.position.y=-length/2;elbow.add(end);
 return {holder,sleeve,shoulder,elbow,end,length};
}
function aim(l,target,pole){
 const root=new T.Vector3(),r=solveIK(root,target,l.length/2,l.length/2,pole);
 l.shoulder.quaternion.setFromUnitVectors(DOWN,r.elbow.clone().normalize());
 const lower=r.end.clone().sub(r.elbow).normalize().applyQuaternion(l.shoulder.quaternion.clone().invert());
 l.elbow.quaternion.setFromUnitVectors(DOWN,lower);return r;
}
export function buildStage(environment="studio"){
 if(!["studio","forest","city"].includes(environment))throw Error("invalid environment");
 const scene=new T.Scene();scene.background=new T.Color(environment==="forest"?0x172e32:0x111d35);scene.fog=new T.FogExp2(scene.background,.032);
 const root=new T.Group();root.name="organic_avatar";scene.add(root);
 const skin=mat(0xc18c66),cloth=mat(0x176f83,.55),pants=mat(0x25354e),shoe=mat(0x172136,.45),hair=mat(0x342820),dark=mat(0x1c1721);
 sphere(root,.28,cloth,[0,1.08,0],[.93,1.33,.63]);sphere(root,.22,pants,[0,.76,0],[1,.64,.75]);
 mesh(root,new T.CylinderGeometry(.08,.095,.15,16),skin,[0,1.43,0]);
 const head=new T.Group();head.position.set(0,1.65,0);root.add(head);
 sphere(head,.228,skin,[0,0,0],[.89,1.12,.83]);sphere(head,.228,hair,[0,.11,-.025],[.94,.67,.89]);
 for(const side of [-1,1])sphere(head,.048,skin,[side*.199,-.015,0],[.65,1.15,.75]);
 const eyes=[];
 for(const side of [-1,1]){
   sphere(head,.039,mat(0xf7f5ee),[side*.075,.025,.166],[1,.78,.35]);
   eyes.push(sphere(head,.023,dark,[side*.075,.026,.180],[.8,1,.42]));
   const brow=sphere(head,.035,hair,[side*.075,.085,.164],[1.2,.18,.28]);brow.rotation.z=side*.10;
 }
 sphere(head,.039,skin,[0,-.034,.191],[.72,.85,1.1]);
 const mouthGeo=new T.SphereGeometry(1,20,12),mp=mouthGeo.attributes.position;
 const closed=[],open=[],smile=[];
 for(let i=0;i<mp.count;i++){
  const x=mp.getX(i),y=mp.getY(i),z=mp.getZ(i);
  closed.push(x*.047,y*.009,z*.009);
  open.push(x*.035,y*.042,z*.014);
  smile.push(x*.064,y*.018+Math.abs(x)*.013,z*.010);
 }
 mouthGeo.setAttribute("position",new T.Float32BufferAttribute(closed,3));
 mouthGeo.morphAttributes.position=[new T.Float32BufferAttribute(open,3),new T.Float32BufferAttribute(smile,3)];mouthGeo.computeVertexNormals();
 const mouth=mesh(head,mouthGeo,dark,[0,-.104,.173]);mouth.updateMorphTargets();
 const arms=[],legs=[];
 for(const side of [-1,1]){
  sphere(root,.087,cloth,[side*.221,1.24,0],[1,1.1,1]);
  const a=limb(root,[side*.225,1.27,0],cloth,.066,.54);
  sphere(a.end,.075,skin,[0,-.02,0],[.7,1,.65]);arms.push(a);
  const l=limb(root,[side*.12,.76,0],pants,.083,.65);
  sphere(l.end,.095,shoe,[0,-.025,.055],[.75,.52,1.3]);legs.push(l);
 }
 const ground=mesh(scene,new T.PlaneGeometry(30,30),mat(environment==="forest"?0x294943:0x29374e,.88),[0,0,0]);ground.rotation.x=-Math.PI/2;ground.castShadow=false;
 const platform=mesh(scene,new T.CylinderGeometry(1.25,1.35,.11,64),mat(0x354b61,.42,.25),[0,.055,0]);root.position.y=.11;
 if(environment==="studio"){
   for(const side of [-1,1]){
    mesh(scene,new T.BoxGeometry(.07,2.8,.10),mat(0x637e98,.35,.5),[side*1.5,1.4,-1.3]);
    mesh(scene,new T.BoxGeometry(.05,2.4,.07),new T.MeshStandardMaterial({color:0x7dd3fc,emissive:0x41b5ef,emissiveIntensity:2}),[side*1.44,1.4,-1.22]);
   }
   mesh(scene,new T.TorusGeometry(1.45,.028,12,64),new T.MeshStandardMaterial({color:0xc4d5ff,emissive:0x386af4,emissiveIntensity:1.2}),[0,1.55,-2.4]);
 }else if(environment==="forest"){
   for(let i=0;i<12;i++){
     const x=(i%6-2.5)*1.1,z=-2-Math.floor(i/6)*2.2,h=1.9+(i%4)*.25;
     mesh(scene,new T.CylinderGeometry(.065,.13,h,10),mat(0x72533c),[x,h/2,z]);
     sphere(scene,.56,mat(i%2?0x3c7558:0x267d6f),[x,h,z],[.8,1.5,.85]);
   }
 }else{
   for(let i=0;i<9;i++){
    const x=(i-4)*.8,h=1.6+(i*7%5)*.38,z=-3-(i%2)*.8;
    mesh(scene,new T.BoxGeometry(.63,h,.70),mat(0x486178,.4,.4),[x,h/2,z]);
    for(let j=0;j<4;j++)mesh(scene,new T.BoxGeometry(.35,.045,.02),new T.MeshStandardMaterial({color:0xfac76e,emissive:0x815723,emissiveIntensity:.8}),[x,.3+j*h/5,z+.36]);
   }
 }
 scene.add(new T.HemisphereLight(0xc6dbff,0x6c4e39,2.0));
 const key=new T.DirectionalLight(0xffe4cc,3.0);key.position.set(3,5,4);key.castShadow=true;key.shadow.mapSize.set(512,512);key.shadow.camera.left=-3;key.shadow.camera.right=3;key.shadow.camera.top=3;key.shadow.camera.bottom=-3;key.shadow.bias=-.0008;scene.add(key);
 const fill=new T.DirectionalLight(0x76c6ff,1.4);fill.position.set(-3,2,2);scene.add(fill);
 const rim=new T.DirectionalLight(0xacc8ff,2.1);rim.position.set(0,3,-3);scene.add(rim);
 const camera=new T.PerspectiveCamera(38,9/16,.05,60);
 function sample(t,mouthOpen=0){
   const w=Math.sin(t*3.4),gesture=.5+.5*Math.sin(t*2.4);
   root.rotation.y=.13*Math.sin(t*1.3);root.position.y=.11+.025*Math.sin(t*6.8);
   for(let i=0;i<2;i++){
    const side=i?1:-1;
    aim(arms[i],new T.Vector3(side*(.20+.14*gesture),-.35+.24*gesture,.10+.17*Math.sin(t*2+side)),new T.Vector3(side,0,.25));
    aim(legs[i],new T.Vector3(side*.035,-.615+.035*Math.max(0,w*side),.12*w*side),new T.Vector3(0,0,1));
   }
   head.rotation.z=.045*Math.sin(t*2);head.rotation.y=.08*Math.sin(t*1.8);
   const blink=(t%2.7)>2.55?.16:1;for(const e of eyes)e.scale.y=blink;
   mouth.morphTargetInfluences[0]=T.MathUtils.clamp(mouthOpen,0,1);
   mouth.morphTargetInfluences[1]=.4*(1-mouth.morphTargetInfluences[0]);
   camera.position.set(.58*Math.sin(t*.65),1.21+.11*Math.cos(t*.7),3.65-.22*Math.sin(t*.65));camera.lookAt(0,1.0,0);camera.updateMatrixWorld();scene.updateMatrixWorld(true);
 }
 sample(0,0);
 return {scene,camera,sample,arms,legs,mouth};
}
