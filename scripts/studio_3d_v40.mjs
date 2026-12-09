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
 const m=mesh(parent,new T.SphereGeometry(r,40,28),material,pos);m.scale.set(...scale);return m;
}
function limb(parent,position,material,radius,length){
 const holder=new T.Group();holder.position.set(...position);parent.add(holder);
 const geometry=new T.CapsuleGeometry(radius,length-2*radius,12,24);geometry.translate(0,-length/2,0);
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
export function buildStage(environment="studio",profile=null,direction=null){
 if(!["studio","forest","city"].includes(environment))throw Error("invalid environment");
 const scene=new T.Scene();scene.background=new T.Color(environment==="forest"?0x172e32:0x111d35);scene.fog=new T.FogExp2(scene.background,.032);
 const root=new T.Group();root.name="organic_avatar";scene.add(root);
 const skin=mat(profile?.skin??0xc18c66),cloth=mat(profile?.shirt??0x176f83,.72),pants=mat(profile?.pants??0x25354e),shoe=mat(0x172136,.45),hair=mat(profile?.hair??0x342820),dark=mat(0x1c1721);
 const accent=mat(profile?.accent??0xd9a657,.62);
 if(profile?.fabric==="woven"){
   // Original repeatable micro-weave bump texture; no network or asset files.
   const n=32,data=new Uint8Array(n*n*4);
   for(let y=0;y<n;y++)for(let x=0;x<n;x++){const i=(y*n+x)*4,v=115+Math.round(24*Math.cos(x*Math.PI/2)+24*Math.cos(y*Math.PI/2));data.set([v,v,v,255],i)}
   const tex=new T.DataTexture(data,n,n);tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(8,8);tex.needsUpdate=true;cloth.bumpMap=tex;cloth.bumpScale=.012;
 }
 const build=profile?.build==="broad"?1.10:profile?.build==="slim"?.91:1;
 const torsoWidth=.93*build;
 sphere(root,.28,cloth,[0,1.08,0],[torsoWidth,1.33,.63]);sphere(root,.22,pants,[0,.76,0],[1,.64,.75]);
 mesh(root,new T.CylinderGeometry(.08,.095,.15,16),skin,[0,1.43,0]);
 const head=new T.Group();head.position.set(0,1.65,0);root.add(head);
 const face=sphere(head,.228,skin,[0,0,0],[.89,1.12,.83]);
 const fp=face.geometry.attributes.position;
 for(let i=0;i<fp.count;i++){const y=fp.getY(i),z=fp.getZ(i),x=fp.getX(i);const jaw=T.MathUtils.smoothstep(y,-.22,-.05);fp.setX(i,x*(.74+.26*jaw));if(z>0)fp.setZ(i,z+.013*Math.exp(-((y+.04)**2+(Math.abs(x)-.10)**2)/.004));}face.geometry.computeVertexNormals();
 sphere(head,.228,hair,[0,.11,-.025],[.94,.67,.89]);
 const cheekMat=mat(0xc08267,.78); if(profile?.skin)cheekMat.color.copy(skin.color).lerp(new T.Color(0xd08078),.18);
 for(const side of [-1,1])sphere(head,.046,cheekMat,[side*.105,-.042,.145],[1,.58,.34]);
 const hairLocks=[];
 for(let i=0;i<16;i++){const a=(i/15-.5)*2.5;const lock=sphere(head,.048,hair,[Math.sin(a)*.157,.164+.019*Math.cos(a*2),.105*Math.cos(a)],[.75,1.20,.78]);lock.rotation.z=-a*.55;hairLocks.push({lock,base:-a*.55});}
 for(const side of [-1,1])sphere(head,.048,skin,[side*.199,-.015,0],[.65,1.15,.75]);
 const eyes=[],brows=[],lids=[],irises=[];
 for(const side of [-1,1]){
   sphere(head,.039,mat(0xf7f5ee),[side*.075,.025,.166],[1,.78,.35]);
   const iris=sphere(head,.025,mat(0x55443a,.28),[side*.075,.026,.181],[.90,1,.36]);irises.push(iris);
   eyes.push(sphere(head,.015,dark,[side*.075,.026,.190],[.85,1,.34]));
   sphere(head,.007,mat(0xffffff,.2),[side*.075-.006,.035,.197],[1,1,.45]);
   const lid=sphere(head,.041,skin,[side*.075,.05,.176],[1,.24,.39]);lids.push(lid);
   const brow=sphere(head,.035,hair,[side*.075,.085,.164],[1.2,.18,.28]);brow.rotation.z=side*.10;brows.push(brow);
 }
 sphere(head,.034,skin,[0,-.027,.184],[.68,1.24,.96]);sphere(head,.025,skin,[0,-.054,.210],[1,.68,.66]);
 const mouthGeo=new T.SphereGeometry(1,20,12),mp=mouthGeo.attributes.position;
 const closed=[],open=[],smile=[],round=[];
 for(let i=0;i<mp.count;i++){
  const x=mp.getX(i),y=mp.getY(i),z=mp.getZ(i);
  closed.push(x*.047,y*.009,z*.009);
  open.push(x*.035,y*.042,z*.014);
  smile.push(x*.064,y*.018+Math.abs(x)*.013,z*.010);round.push(x*.025,y*.032,z*.012);
 }
 mouthGeo.setAttribute("position",new T.Float32BufferAttribute(closed,3));
 mouthGeo.morphAttributes.position=[new T.Float32BufferAttribute(open,3),new T.Float32BufferAttribute(smile,3),new T.Float32BufferAttribute(round,3)];mouthGeo.computeVertexNormals();
 const mouth=mesh(head,mouthGeo,dark,[0,-.104,.173]);mouth.updateMorphTargets();
 const lip=mesh(head,new T.TorusGeometry(.046,.0045,12,48),mat(0x996052,.7),[0,-.104,.177]);lip.scale.y=.24;
 const teeth=mesh(head,new T.BoxGeometry(.049,.008,.007),mat(0xfff2de,.38),[0,-.093,.184]);teeth.visible=false;
 const arms=[],legs=[];
 const secondary=[];
 if(profile){
   if(profile.hair_style==="curly"){
      for(let i=0;i<13;i++){const a=i*2.39996;sphere(head,.077,hair,[Math.cos(a)*.145,.15+.035*Math.sin(i),Math.sin(a)*.13-.025],[1,.88,1])}
   }else if(profile.hair_style==="long"){
      for(const side of [-1,1])sphere(head,.14,hair,[side*.155,-.075,-.078],[.7,1.8,.8]);
   }else{
      for(let i=0;i<5;i++){const tuft=sphere(head,.073,hair,[-.115+i*.053,.16,.095],[1,.72,1.2]);tuft.rotation.z=-.28}
   }
   if(profile.outfit==="jacket"||profile.outfit==="formal"){
      for(const side of [-1,1]){
        const lapel=mesh(root,new T.BoxGeometry(.06,.24,.025),accent,[side*.075,1.25,.169]);lapel.rotation.z=side*.32;
      }
      for(let i=0;i<3;i++)sphere(root,.016,accent,[0,1.14-i*.095,.184],[1,1,.55]);
   }else{
      mesh(root,new T.BoxGeometry(.16,.035,.021),accent,[0,1.19,.181]);
   }
   if(profile.accessory==="glasses"){
     for(const side of [-1,1]){const frame=mesh(head,new T.TorusGeometry(.051,.006,8,32),accent,[side*.075,.026,.19]);frame.rotation.z=0}
     mesh(head,new T.BoxGeometry(.052,.009,.009),accent,[0,.026,.196]);
   }else if(profile.accessory==="scarf"){
     const ring=mesh(root,new T.TorusGeometry(.105,.033,12,32),accent,[0,1.43,0]);ring.rotation.x=Math.PI/2;
     let parent=root;
     for(let i=0;i<5;i++){
        const joint=new T.Group();joint.position.set(...(i===0?[.10,1.40,.19]:[0,-.075,0]));parent.add(joint);
        const flap=mesh(joint,new T.BoxGeometry(.09,.083,.025),accent,[0,-.04,0]);secondary.push(joint);parent=joint;
     }
   }
 }
 for(const side of [-1,1]){
  sphere(root,.087,cloth,[side*.221,1.24,0],[1,1.1,1]);
  const a=limb(root,[side*.225,1.27,0],cloth,.066,.54);
  sphere(a.end,.075,skin,[0,-.02,0],[.7,1,.65]);arms.push(a);
  const l=limb(root,[side*.12,.76,0],pants,.083,.69);
  const foot=sphere(l.end,.095,shoe,[0,-.025,.055],[.75,.52,1.3]);l.foot=foot;legs.push(l);
 }
 const groundMat=mat(environment==="forest"?0x294943:0x29374e,.84);
 const texSize=128,pixels=new Uint8Array(texSize*texSize*4);
 for(let y=0;y<texSize;y++)for(let x=0;x<texSize;x++){const i=(y*texSize+x)*4;const n=((x*73856093^y*19349663)>>>0)%29;const v=185+n+(x%32===0||y%32===0?-40:0);pixels.set([v,v,v,255],i);}
 const floorTexture=new T.DataTexture(pixels,texSize,texSize);floorTexture.wrapS=floorTexture.wrapT=T.RepeatWrapping;floorTexture.repeat.set(12,12);floorTexture.needsUpdate=true;groundMat.map=floorTexture;groundMat.bumpMap=floorTexture;groundMat.bumpScale=.022;
 const ground=mesh(scene,new T.PlaneGeometry(30,30),groundMat,[0,0,0]);ground.rotation.x=-Math.PI/2;ground.castShadow=false;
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
 // Original procedural set dressing, no external textures.
 if(environment==="studio"){for(let i=0;i<11;i++){mesh(scene,new T.BoxGeometry(.18,2.8,.08),mat(i%2?0x26364b:0x30445b,.55),[(i-5)*.24,1.4,-2.65]);}}
 else if(environment==="forest"){for(let i=0;i<36;i++){const a=i*2.39996,rad=1.5+(i%7)*.24;const x=Math.sin(a)*rad,z=-Math.abs(Math.cos(a)*rad)-.7;const leaf=sphere(scene,.08,mat(0x5e9360,.9),[x,.07,z],[1.6,.45,.9]);leaf.rotation.y=a;}}
 else{for(let i=0;i<18;i++){const x=(i%9-4)*.8,z=-2.65-(Math.floor(i/9)*.6);mesh(scene,new T.BoxGeometry(.24,.13,.025),new T.MeshStandardMaterial({color:0xf6d6a0,emissive:0x8b5f26,emissiveIntensity:.5}),[x,1.15+Math.floor(i/9)*.48,z]);}}
 scene.add(new T.HemisphereLight(0xc6dbff,0x6c4e39,1.3));
 const key=new T.DirectionalLight(0xffe4cc,3.0);key.position.set(3,5,4);key.castShadow=true;key.shadow.mapSize.set(1536,1536);key.shadow.camera.left=-3;key.shadow.camera.right=3;key.shadow.camera.top=3;key.shadow.camera.bottom=-3;key.shadow.bias=-.0008;scene.add(key);
 const fill=new T.DirectionalLight(0x76c6ff,.9);fill.position.set(-3,2,2);scene.add(fill);
 const rim=new T.DirectionalLight(0xacc8ff,2.1);rim.position.set(0,3,-3);scene.add(rim);
 const camera=new T.PerspectiveCamera(38,9/16,.05,60);
 function sample(t,mouthOpen=0){
   const mode=direction?.acting||"explain",strength={calm:.5,explain:1,curious:.72,confident:.85}[mode];
   const w=Math.sin(t*3.4),gesture=(.5+.5*Math.sin(t*2.4))*strength;
   root.rotation.y=.035*Math.sin(t*1.3);root.position.y=.075+.008*Math.sin(t*2.1);
   for(let i=0;i<2;i++){
    const side=i?1:-1;
    aim(arms[i],new T.Vector3(side*(.12+.12*gesture),-.43+.22*gesture,.13+.09*Math.sin(t*2+side)),new T.Vector3(side,0,.25));
    // Stationary presenter: feet stay near a fixed stage contact plane.
    const inv=root.quaternion.clone().invert();
    const foot=new T.Vector3(side*.155,.11+.074,.04).sub(root.position).applyQuaternion(inv).sub(legs[i].holder.position);
    aim(legs[i],foot,new T.Vector3(0,0,1));
   }
   head.rotation.z=.045*Math.sin(t*2)+(mode==="curious"?.055:0);head.rotation.y=.08*Math.sin(t*1.8);
   for(let i=0;i<brows.length;i++){brows[i].position.y=.085+.012*gesture;brows[i].rotation.z=(i?1:-1)*(.10+.10*Math.sin(t*1.1))}
   // Analytic secondary motion, bounded and independent of evaluation order (not a cloth solver).
   // Damped spring response sampled from rest on a fixed time grid; no frame-order dependency.
   const spring=(phase)=>{let x=0,v=0;const dt=1/120;for(let i=0;i<Math.min(7200,Math.floor(Math.max(0,t)*120));i++){const target=.15*Math.sin(i*dt*3.1-phase);v+=(38*(target-x)-9*v)*dt;x+=v*dt;}return x};
   secondary.forEach((j,i)=>{j.rotation.x=-.10+spring(i*.5);j.rotation.z=spring(i*.5+1)*.5});
   hairLocks.forEach(({lock,base},i)=>{lock.rotation.z=base+spring(i*.25)*.16;})
   const blink=1-.96*Math.max(0,1-Math.abs((t%3.1)-2.85)/.12);
   for(let i=0;i<2;i++){eyes[i].scale.y=blink;irises[i].scale.y=blink;lids[i].scale.y=.24+(1-blink)*.8;lids[i].position.y=.05-(1-blink)*.026;}
   const level=T.MathUtils.clamp(mouthOpen,0,1),roundness=direction?.acting==="curious"?.28:.16;
   mouth.morphTargetInfluences[0]=level*(1-roundness);
   mouth.morphTargetInfluences[1]=.34*(1-level);
   mouth.morphTargetInfluences[2]=level*roundness;
   const shot=direction?.shot||"wide";
   const distance={wide:3.85,medium:2.75,close:1.85,orbit:3.4}[shot],look={wide:1,medium:1.28,close:1.58,orbit:1.1}[shot];
   const azimuth=shot==="orbit"?.32*Math.sin(t*.65):.10*Math.sin(t*.55);
   camera.position.set(distance*Math.sin(azimuth),look+.14+.08*Math.cos(t*.7),distance*Math.cos(azimuth));camera.lookAt(0,look,0);camera.updateMatrixWorld();scene.updateMatrixWorld(true);
   // Counter-rotate shoes relative to limb to maintain a level sole.
   for(const l of legs){const q=l.end.getWorldQuaternion(new T.Quaternion());l.foot.quaternion.copy(q.invert());l.foot.position.set(0,-.025,.055).applyQuaternion(q);}
   scene.updateMatrixWorld(true);
 }
 sample(0,0);
 function facial(m){mouth.morphTargetInfluences[0]=m[0];mouth.morphTargetInfluences[1]=m[1];mouth.morphTargetInfluences[2]=m[2];lip.scale.set(1+.25*m[1]-.3*m[2],.22+.65*m[0]+.2*m[2],1);teeth.visible=m[0]>.36;teeth.position.y=-.104+.024*m[0];}
 return {scene,camera,sample,arms,legs,mouth,facial};
}