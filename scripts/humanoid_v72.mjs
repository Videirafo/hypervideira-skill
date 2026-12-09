import * as T from 'three';
import {twoBone} from './motion_v64.mjs';
const defs=[
 ['leftArm','Skeleton_arm_joint_L__4_','Skeleton_arm_joint_L__3_','Skeleton_arm_joint_L__2_',[11,13,15]],
 ['rightArm','Skeleton_arm_joint_R','Skeleton_arm_joint_R__2_','Skeleton_arm_joint_R__3_',[12,14,16]],
 ['leftLeg','leg_joint_L_1','leg_joint_L_2','leg_joint_L_3',[23,25,27]],
 ['rightLeg','leg_joint_R_1','leg_joint_R_2','leg_joint_R_3',[24,26,28]]
];
const v=()=>new T.Vector3(),q=()=>new T.Quaternion(),clamp=x=>Math.min(1,Math.max(0,x));
const pt=p=>new T.Vector3(-p.x,-p.y,-p.z);
const pos=b=>b.getWorldPosition(v());
export function humanoidRig(root){
 root.updateMatrixWorld(true);
 const chains=defs.map(([name,an,bn,cn,indices])=>{
  const [a,b,c]=[an,bn,cn].map(n=>root.getObjectByName(n));
  if(!a?.isBone||!b?.isBone||!c?.isBone)throw Error('Missing humanoid chain '+name);
  const link=(bone,child)=>({bone,rest:bone.quaternion.clone(),axis:pos(child).sub(pos(bone)).normalize().applyQuaternion(bone.getWorldQuaternion(q()).invert())});
  return {name,a,b,c,indices,links:[link(a,b),link(b,c)]};
 });
 return {root,chains};
}
function aim(l,d){
 const local=d.clone().normalize().applyQuaternion(l.bone.parent.getWorldQuaternion(q()).invert());
 l.bone.quaternion.copy(q().setFromUnitVectors(l.axis.clone().applyQuaternion(l.rest),local).multiply(l.rest));l.bone.updateMatrixWorld(true);
}
export function solveHumanoid(r,row,amount=1){
 const report=[];
 for(const chain of r.chains)for(const l of chain.links)l.bone.quaternion.copy(l.rest);
 r.root.updateMatrixWorld(true);
 for(const ch of r.chains){
  const landmarks=ch.indices.map(i=>row.body?.[i]);
  if(!landmarks.every(x=>x&&x.visibility>=.45&&[x.x,x.y,x.z].every(Number.isFinite))){report.push({name:ch.name,observed:false});continue}
  const [s,e,w]=landmarks.map(pt),a=pos(ch.a),b=pos(ch.b),c=pos(ch.c);
  const l1=a.distanceTo(b),l2=b.distanceTo(c),len=s.distanceTo(e)+e.distanceTo(w);
  if(Math.min(l1,l2,len)<1e-6){report.push({name:ch.name,observed:false});continue}
  const scale=(l1+l2)/len,target=c.clone().lerp(a.clone().add(w.clone().sub(s).multiplyScalar(scale)),clamp(amount)),pole=a.clone().add(e.clone().sub(s).multiplyScalar(scale));
  const ik=twoBone(a,target,pole,l1,l2);
  aim(ch.links[0],ik.elbow.clone().sub(a));aim(ch.links[1],ik.end.clone().sub(pos(ch.b)));
  report.push({name:ch.name,observed:true,error:pos(ch.c).distanceTo(ik.end),clamped:ik.clamped});
 }
 return report;
}
export function clothGrid(t){
 // Original pinned 9x11 patch, Verlet constraints, sphere torso proxy.
 const cols=9,rows=11,spacing=.065,n=cols*rows,dt=1/120;
 const p=Array.from({length:n},(_,i)=>new T.Vector3((i%cols-4)*spacing,-Math.floor(i/cols)*spacing,.16)),old=p.map(x=>x.clone()),rest=p.map(x=>x.clone()),edges=[];
 for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){let i=y*cols+x;if(x+1<cols)edges.push([i,i+1,spacing]);if(y+1<rows)edges.push([i,i+cols,spacing]);if(x+1<cols&&y+1<rows)edges.push([i,i+cols+1,spacing*Math.SQRT2]);if(x&&y+1<rows)edges.push([i,i+cols-1,spacing*Math.SQRT2]);}
 let contacts=0;const center=new T.Vector3(0,-.34,0);
 for(let f=0;f<Math.floor(Math.min(5,Math.max(0,t))*120);f++){
  for(let i=cols;i<n;i++){const x=p[i].clone();p[i].add(x.clone().sub(old[i]).multiplyScalar(.98));p[i].y-=9.81*dt*dt;p[i].z+=Math.sin(f*dt*4+i*.13)*dt*dt*2;old[i]=x}
  for(let k=0;k<4;k++){for(let i=0;i<cols;i++)p[i].copy(rest[i]);for(const [i,j,L] of edges){const d=p[j].clone().sub(p[i]),l=d.length();if(l<1e-8)continue;d.multiplyScalar((l-L)/l);p[j].addScaledVector(d,i<cols?-1:-.5);if(i>=cols)p[i].addScaledVector(d,.5)}
   for(let i=cols;i<n;i++){const d=p[i].clone().sub(center),l=d.length();if(l<.23){if(l<1e-8)d.set(0,0,1);else d.divideScalar(l);p[i].copy(center).addScaledVector(d,.23);contacts++}}}
 }
 return {points:p.map(x=>x.toArray()),contacts,maxError:Math.max(...edges.map(([a,b,L])=>Math.abs(p[a].distanceTo(p[b])-L)))};
}
export function projectSettings(x){
 if(x?.schema!=='videira.studio-v72/1'||!Number.isFinite(x.amount)||x.amount<0||x.amount>1||!Number.isFinite(x.head)||x.head<.8||x.head>1.2||!['wide','close','orbit'].includes(x.camera)||typeof x.physics!=='boolean'||typeof x.human!=='boolean'||x.publication_authorized!==false)throw Error('Invalid settings');
 return {amount:x.amount,head:x.head,camera:x.camera,physics:x.physics,human:x.human};
}

 // World-space ankle target, with explicit residual for unreachable targets.
export function lockFoot(r,name,target){
 const ch=r.chains.find(c=>c.name===name);
 if(!ch||!name.endsWith('Leg')||!target.toArray().every(Number.isFinite))throw Error('Invalid foot target');
 r.root.updateMatrixWorld(true);
 const a=pos(ch.a),b=pos(ch.b),c=pos(ch.c);
 const ik=twoBone(a,target,b,a.distanceTo(b),b.distanceTo(c));
 aim(ch.links[0],ik.elbow.clone().sub(a));
 aim(ch.links[1],ik.end.clone().sub(pos(ch.b)));
 r.root.updateMatrixWorld(true);
 return {name,error:pos(ch.c).distanceTo(target),clamped:ik.clamped};
}