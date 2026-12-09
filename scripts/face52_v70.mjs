// Experimental 52-channel, region-based facial deformation on the original stylized mesh.
import * as T from "three";
const specs={};
function add(name,x,y,dx,dy,dz,rx=.30,ry=.25){specs[name]=[x,y,dx,dy,dz,rx,ry]}
for(const [side,x,s] of [["Left",-.34,-1],["Right",.34,1]]){
 add("eyeBlink"+side,x,.16,0,-.045,-.012,.24,.16);
 add("eyeLookDown"+side,x,.12,0,-.014,.009,.22,.14);
 add("eyeLookIn"+side,x,.13,-s*.021,0,.004,.23,.15);
 add("eyeLookOut"+side,x,.13,s*.021,0,.004,.23,.15);
 add("eyeLookUp"+side,x,.18,0,.021,.006,.22,.14);
 add("eyeSquint"+side,x,.10,0,.022,.018,.22,.15);
 add("eyeWide"+side,x,.18,0,.040,-.010,.25,.22);
 add("browDown"+side,x,.37,0,-.045,.016,.26,.16);
 add("browOuterUp"+side,s*.56,.40,0,.042,.008,.25,.18);
 add("cheekSquint"+side,s*.48,-.07,0,.035,.022,.31,.28);
 add("noseSneer"+side,s*.14,-.13,s*.009,.020,.018,.19,.17);
 add("mouthSmile"+side,s*.26,-.44,s*.035,.039,.006,.23,.19);
 add("mouthFrown"+side,s*.26,-.44,s*.019,-.041,.005,.23,.19);
 add("mouthDimple"+side,s*.28,-.43,s*.028,.008,-.020,.20,.16);
 add("mouthStretch"+side,s*.30,-.45,s*.049,0,-.004,.23,.19);
 add("mouthPress"+side,s*.14,-.43,0,.006,-.026,.22,.14);
 add("mouthLowerDown"+side,s*.14,-.50,0,-.037,.009,.24,.15);
 add("mouthUpperUp"+side,s*.14,-.35,0,.037,.010,.24,.15);
}
add("jawForward",0,-.69,0,0,.056,.60,.31);
add("jawLeft",0,-.68,-.046,0,.005,.60,.32);
add("jawRight",0,-.68,.046,0,.005,.60,.32);
add("jawOpen",0,-.71,0,-.066,.015,.60,.34);
add("mouthClose",0,-.44,0,.015,-.014,.33,.18);
add("mouthFunnel",0,-.43,0,-.015,.044,.30,.24);
add("mouthPucker",0,-.43,0,0,.049,.24,.18);
add("mouthLeft",0,-.43,-.041,0,.008,.37,.23);
add("mouthRight",0,-.43,.041,0,.008,.37,.23);
add("mouthRollLower",0,-.50,0,.017,-.023,.29,.15);
add("mouthRollUpper",0,-.35,0,-.018,-.022,.29,.15);
add("mouthShrugLower",0,-.54,0,.027,.018,.32,.20);
add("mouthShrugUpper",0,-.34,0,.023,.020,.32,.19);
add("browInnerUp",0,.38,0,.044,.009,.31,.16);
add("cheekPuff",0,-.23,0,0,.042,.70,.29);
add("tongueOut",0,-.47,0,-.010,.026,.20,.14);
export const CHANNELS=Object.freeze(Object.keys(specs));
if(CHANNELS.length!==52)throw Error("expected 52 channels");
export function attachFace(head,mouth){
 const skin=head.children.find(o=>o.isMesh&&o.geometry?.attributes?.position&&o!==mouth);
 if(!skin)throw Error("head skin unavailable");
 skin.geometry=skin.geometry.clone();
 const geo=skin.geometry,pos=geo.attributes.position,r=Math.max(...Array.from({length:pos.count},(_,i)=>Math.abs(pos.getY(i))));
 if(!(r>.1&&r<.5))throw Error("unexpected head radius");
 const morphs=CHANNELS.map(name=>{
  const [cx,cy,dx,dy,dz,rx,ry]=specs[name],data=[];
  for(let i=0;i<pos.count;i++){
   const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i),front=Math.max(0,z/r);
   const w=Math.exp(-((x/r-cx)**2/(rx*rx)+(y/r-cy)**2/(ry*ry)))*front;
   data.push(x+dx*w,y+dy*w,z+dz*w);
  }
  const attr=new T.Float32BufferAttribute(data,3);attr.name=name;return attr;
 });
 geo.morphAttributes.position=morphs;skin.updateMorphTargets();
 const tongue=new T.Mesh(new T.SphereGeometry(.026,16,12),new T.MeshStandardMaterial({color:0xb66a78,roughness:.7}));tongue.position.set(0,-.115,.175);tongue.scale.set(.9,.33,.9);tongue.visible=false;head.add(tongue);
 function apply(values){
  for(const k of Object.keys(values))if(!CHANNELS.includes(k)||!Number.isFinite(values[k])||values[k]<0||values[k]>1)throw Error("invalid facial channel");
  skin.morphTargetInfluences.fill(0);
  for(const [k,v] of Object.entries(values))skin.morphTargetInfluences[skin.morphTargetDictionary[k]]=v;
  tongue.visible=(values.tongueOut||0)>.05;tongue.position.z=.175+.025*(values.tongueOut||0);
 }
 return {skin,tongue,apply,channels:CHANNELS};
}
