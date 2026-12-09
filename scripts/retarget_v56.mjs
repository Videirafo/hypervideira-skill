import * as T from 'three';
const canon=s=>s.replace(/[^a-z0-9]/gi,'').toLowerCase();
const limbs=[['UpperArmL','LowerArmL',11,13],['LowerArmL','Palm2L',13,15],['UpperArmR','LowerArmR',12,14],['LowerArmR','Palm2R',14,16],['UpperLegL','LowerLegL',23,25],['UpperLegR','LowerLegR',24,26]];
const clamp=x=>Math.max(0,Math.min(1,x));
export function faceWeights(b={}){
 const get=n=>Number.isFinite(b[n])?clamp(b[n]):0;
 return {Angry:(get('browDownLeft')+get('browDownRight'))*.5,Surprised:clamp(get('jawOpen')*.7+(get('eyeWideLeft')+get('eyeWideRight'))*.15),Sad:(get('mouthFrownLeft')+get('mouthFrownRight'))*.5};
}
export function rig(root){
 const bones=new Map(),faces=[];root.traverse(o=>{if(o.isBone)bones.set(canon(o.name),o);if(o.morphTargetDictionary)faces.push(o)});
 root.updateMatrixWorld(true);
 const links=limbs.map(([a,b,i,j])=>{
  const bone=bones.get(canon(a)),child=bones.get(canon(b));if(!bone||!child)throw Error('Missing bone '+a);
  const v=child.getWorldPosition(new T.Vector3()).sub(bone.getWorldPosition(new T.Vector3())).normalize().applyQuaternion(bone.getWorldQuaternion(new T.Quaternion()).invert());
  return {bone,child,i,j,v,rest:bone.quaternion.clone()};
 });
 return {root,links,faces,head:bones.get('head'),names:[...bones.keys()]};
}
export function applyCapture(r,row,amount=1){
 let applied=0;
 for(const l of r.links)l.bone.quaternion.copy(l.rest);
 r.root.updateMatrixWorld(true);
 for(const l of r.links){
  const a=row.body?.[l.i],b=row.body?.[l.j];if(!a||!b||Math.min(a.visibility,b.visibility)<.45)continue;
  const d=new T.Vector3(-(b.x-a.x),-(b.y-a.y),-(b.z-a.z));if(!Number.isFinite(d.lengthSq())||d.lengthSq()<1e-8)continue;
  d.normalize().applyQuaternion(l.bone.parent.getWorldQuaternion(new T.Quaternion()).invert());
  const restDir=l.v.clone().applyQuaternion(l.rest);
  const q=new T.Quaternion().setFromUnitVectors(restDir,d).multiply(l.rest);
  l.bone.quaternion.copy(l.rest).slerp(q,clamp(amount));l.bone.updateMatrixWorld(true);applied++;
 }
 const w=faceWeights(row.blendshapes);let mapped=0;
 for(const m of r.faces)for(const [name,i] of Object.entries(m.morphTargetDictionary))if(name in w){m.morphTargetInfluences[i]=w[name];mapped++}
 return {applied,mapped,weights:w,rotations:r.links.map(l=>l.bone.quaternion.toArray())};
}
export function sampleCapture(data,t){
 const f=data.frames;if(!Array.isArray(f)||!f.length)throw Error('capture empty');
 const ms=Math.max(0,t*1000);let i=f.findIndex(x=>x.timestamp_ms>=ms);if(i<0)i=f.length-1;
 if(i===0)return f[0];const a=f[i-1],b=f[i],u=clamp((ms-a.timestamp_ms)/Math.max(1,b.timestamp_ms-a.timestamp_ms));
 const body=a.body?.length===33&&b.body?.length===33?a.body.map((v,j)=>Object.fromEntries(['x','y','z','visibility'].map(k=>[k,v[k]+(b.body[j][k]-v[k])*u]))):[];
 const blendshapes={};for(const k of new Set([...Object.keys(a.blendshapes||{}),...Object.keys(b.blendshapes||{})]))blendshapes[k]=(a.blendshapes?.[k]||0)*(1-u)+(b.blendshapes?.[k]||0)*u;
 return {body,blendshapes};
}
export function physics(t){
 // Fixed step, equal-mass spheres, impulse response and positional correction.
 const bodies=[{p:new T.Vector3(-.8,1.6,1),v:new T.Vector3(.9,.1,0),r:.24},{p:new T.Vector3(.8,1.25,1),v:new T.Vector3(-.9,.15,0),r:.24}];let impacts=0;
 const dt=1/120;for(let i=0;i<Math.floor(Math.min(10,Math.max(0,t))*120);i++){
  for(const b of bodies){b.v.y-=9.81*dt;b.p.addScaledVector(b.v,dt);if(b.p.y<b.r){b.p.y=b.r;if(b.v.y<-.12){b.v.y*=-.72;impacts++}else b.v.y=0;b.v.x*=.99}if(Math.abs(b.p.x)>1.65-b.r){b.p.x=Math.sign(b.p.x)*(1.65-b.r);b.v.x*=-.8;impacts++}}
  const [a,b]=bodies,n=b.p.clone().sub(a.p),len=n.length(),min=a.r+b.r;
  if(len<min){if(len<1e-8)n.set(1,0,0);else n.divideScalar(len);a.p.addScaledVector(n,-(min-len)/2);b.p.addScaledVector(n,(min-len)/2);const rel=b.v.clone().sub(a.v).dot(n);if(rel<0){a.v.addScaledVector(n,rel*.85);b.v.addScaledVector(n,-rel*.85);impacts++}}
 }
 return {bodies:bodies.map(b=>b.p.toArray()),impacts};
}
