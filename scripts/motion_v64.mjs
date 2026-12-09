import * as T from 'three';
import {rig,applyCapture,sampleCapture,faceWeights,physics} from './retarget_v56.mjs';
export {rig,applyCapture,sampleCapture,physics};
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
export function twoBone(a,target,pole,l1,l2){
 if(!(l1>0&&l2>0))throw Error('invalid bone lengths');
 const axis=target.clone().sub(a),dist=axis.length();if(dist<1e-8)axis.set(0,-1,0);else axis.divideScalar(dist);
 const d=clamp(dist,Math.abs(l1-l2)+1e-5,l1+l2-1e-5),x=(l1*l1-l2*l2+d*d)/(2*d);
 let n=pole.clone().sub(a);n.addScaledVector(axis,-n.dot(axis));if(n.lengthSq()<1e-8){n=new T.Vector3(0,0,1);if(Math.abs(axis.z)>.95)n.set(1,0,0);n.addScaledVector(axis,-n.dot(axis))}n.normalize();
 return {elbow:a.clone().addScaledVector(axis,x).addScaledVector(n,Math.sqrt(Math.max(0,l1*l1-x*x))),end:a.clone().addScaledVector(axis,d),clamped:Math.abs(d-dist)>1e-5};
}
const point=v=>new T.Vector3(-v.x,-v.y,-v.z);
function aim(link,world){
 const d=world.clone().normalize().applyQuaternion(link.bone.parent.getWorldQuaternion(new T.Quaternion()).invert());
 const q=new T.Quaternion().setFromUnitVectors(link.v.clone().applyQuaternion(link.rest),d).multiply(link.rest);
 link.bone.quaternion.copy(q);link.bone.updateMatrixWorld(true);
}
export function solveArms(r,row,amount){
 let solved=0,errors=[];
 for(const [i,indices] of [[0,[11,13,15]],[2,[12,14,16]]]){
  const a=r.links[i],b=r.links[i+1],pts=indices.map(j=>row.body?.[j]);if(!pts.every(v=>v&&v.visibility>=.45))continue;
  const [s,e,w]=pts.map(point),p=a.bone.getWorldPosition(new T.Vector3()),mid=b.bone.getWorldPosition(new T.Vector3()),end=b.child.getWorldPosition(new T.Vector3());
  const l1=p.distanceTo(mid),l2=mid.distanceTo(end),sourceLen=s.distanceTo(e)+e.distanceTo(w);if(Math.min(l1,l2,sourceLen)<1e-5)continue;
  const target=p.clone().add(w.clone().sub(s).multiplyScalar((l1+l2)/sourceLen));target.lerp(end,1-clamp(amount));
  const pole=p.clone().add(e.clone().sub(s).multiplyScalar((l1+l2)/sourceLen));
  const q=twoBone(p,target,pole,l1,l2);aim(a,q.elbow.clone().sub(p));aim(b,q.end.clone().sub(b.bone.getWorldPosition(new T.Vector3())));
  errors.push(b.child.getWorldPosition(new T.Vector3()).distanceTo(q.end));solved++;
 }
 return {solved,errors};
}
export function mouthAt(track,t){
 const c=track.cues.find(x=>x.start<=t&&t<x.end);return c?({A:.02,B:.17,C:.43,D:.9,E:.6,F:.35,G:.2,H:.3,X:0}[c.value]||0):0;
}
export function applyFace(r,channels,mouth){
 const w=faceWeights(channels);w.Surprised=clamp(mouth); // surrogate jaw channel, not native phonemes
 let native=0;const names=new Set();
 for(const m of r.faces)for(const [n,i] of Object.entries(m.morphTargetDictionary)){if(n in channels){m.morphTargetInfluences[i]=clamp(channels[n]);names.add(n);native++}else if(n in w)m.morphTargetInfluences[i]=w[n]}
 return {inputChannels:Object.keys(channels).length,nativeChannels:names.size,approximateChannels:3,mouth};
}
export function strand(t,anchor,wind=1){
 // Verlet chain, fixed root, distance constraints and sphere contact.
 const n=9,L=.075,dt=1/120,p=Array.from({length:n},(_,i)=>new T.Vector3(0,-i*L,0)),old=p.map(x=>x.clone());let contacts=0;
 for(let f=0;f<Math.floor(clamp(t,0,5)*120);f++){
  const time=f*dt;
  for(let i=1;i<n;i++){const x=p[i].clone(),v=x.clone().sub(old[i]).multiplyScalar(.985);p[i].add(v).add(new T.Vector3(Math.sin(time*4+i*.3)*wind*dt*dt*3,-9.81*dt*dt,0));old[i]=x}
  for(let k=0;k<5;k++){p[0].set(0,0,0);for(let i=1;i<n;i++){const d=p[i].clone().sub(p[i-1]),len=d.length();if(len<1e-8)continue;const correction=d.multiplyScalar((len-L)/len);p[i].addScaledVector(correction,i===1?-1:-.5);if(i>1)p[i-1].addScaledVector(correction,.5)}
   for(let i=1;i<n;i++){const c=new T.Vector3(0,-.34,0),v=p[i].clone().sub(c),len=v.length();if(len<.13){if(len<1e-8)v.set(1,0,0);else v.divideScalar(len);p[i].copy(c).addScaledVector(v,.13);contacts++}}}
 }
 return {points:p.map(v=>v.add(anchor).toArray()),contacts};
}
