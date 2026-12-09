import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {rig,applyCapture,sampleCapture,physics,solveArms,mouthAt,applyFace,strand} from './motion_v64.mjs';
const scene=new T.Scene();scene.background=new T.Color(0x142034);scene.fog=new T.Fog(0x142034,9,25);
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setPixelRatio(1);renderer.setSize(1080,1920);renderer.toneMapping=T.ACESFilmicToneMapping;renderer.shadowMap.enabled=true;
const cam=new T.PerspectiveCamera(39,1080/1920,.1,60);
const asset=await new GLTFLoader().loadAsync('/asset.glb');
const tracks=await fetch('/mouth.json').then(r=>r.json());if(tracks.length!==2)throw Error('Two dialogue tracks required');
const human=await new GLTFLoader().loadAsync('/human.glb'),prop=await new GLTFLoader().loadAsync('/prop.glb');
const capture=await fetch('/capture.json').then(r=>{if(!r.ok)throw Error('Capture not available');return r.json()});
const bodyCapture=await fetch('/body.json').then(r=>{if(!r.ok)throw Error('Body capture not available');return r.json()});
function poseAt(t){return {body:sampleCapture(bodyCapture,t).body,blendshapes:sampleCapture(capture,t).blendshapes}}
if(capture.schema!=='videira.capture/1'||capture.authorization!=='operator_attested'||capture.frames.length>450)throw Error('Invalid capture');
const floor=new T.Mesh(new T.CircleGeometry(12,64),new T.MeshStandardMaterial({color:0x273b50,roughness:.8}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
scene.add(new T.HemisphereLight(0xcfeaff,0x41364e,2));
const light=new T.DirectionalLight(0xffe2bd,3);light.position.set(3,6,4);light.castShadow=true;light.shadow.mapSize.set(1024,1024);scene.add(light);
const fill=new T.DirectionalLight(0x7ad7ff,2);fill.position.set(-4,3,-2);scene.add(fill);
asset.scene.updateMatrixWorld(true);
const sourceBox=new T.Box3().setFromObject(asset.scene),sourceSize=sourceBox.getSize(new T.Vector3()),sourceCenter=sourceBox.getCenter(new T.Vector3());
if(!Number.isFinite(sourceSize.y)||sourceSize.y<.1||sourceSize.y>20)throw Error('Invalid reference scale');
const actors=[];
for(let i=0;i<2;i++){
 const model=clone(asset.scene),group=new T.Group();scene.add(group);group.add(model);
 const s=1.85/sourceSize.y;
 model.scale.setScalar(s);model.position.set(-sourceCenter.x*s,-sourceBox.min.y*s,-sourceCenter.z*s);group.position.x=i?0.88:-0.88;
 model.traverse(o=>{if(o.isMesh){o.material=Array.isArray(o.material)?o.material.map(m=>m.clone()):o.material.clone();for(const m of [].concat(o.material))if(i&&m.color)m.color.lerp(new T.Color(0x6ab9f1),.35);o.castShadow=true;}});
 group.updateMatrixWorld(true);const r=rig(model);actors.push({group,model,r,headRest:r.head?.scale.clone()});
}
if(actors[0].r.links[0].bone===actors[1].r.links[0].bone)throw Error('Shared skeleton');
const spheres=[0xffab5c,0x70d8e9].map(color=>{const m=new T.Mesh(new T.SphereGeometry(.24,24,16),new T.MeshStandardMaterial({color,metalness:.25,roughness:.32}));m.castShadow=true;scene.add(m);return m});
for(let i=0;i<9;i++){const p=new T.Mesh(new T.BoxGeometry(.09,3,.12),new T.MeshStandardMaterial({color:0x39516e}));p.position.set((i-4)*.52,1.5,-3);scene.add(p)}
// Catalog preview assets are independent of the two dialogue rigs.
function place(model,h,x,z){model.updateMatrixWorld(true);const b=new T.Box3().setFromObject(model),c=b.getCenter(new T.Vector3()),s=h/b.getSize(new T.Vector3()).y;if(!Number.isFinite(s)||s<=0)throw Error('asset scale');const g=new T.Group();g.add(model);model.scale.multiplyScalar(s);model.position.set(-c.x*s,-b.min.y*s,-c.z*s);g.position.set(x,0,z);scene.add(g);return g}
const humanGroup=place(human.scene,1.65,0,-1.9),propGroup=place(prop.scene,.4,0,1.2);humanGroup.visible=false;
const humanMixer=new T.AnimationMixer(human.scene);if(human.animations.length)humanMixer.clipAction(human.animations[0]).play();
const strands=actors.map(()=>{const geo=new T.BufferGeometry();geo.setAttribute('position',new T.BufferAttribute(new Float32Array(27),3));const line=new T.Line(geo,new T.LineBasicMaterial({color:0xf4b36a}));line.frustumCulled=false;scene.add(line);return line});
const options={amount:.75,head:1,physics:true,camera:'wide',human:false};
function draw(t){
 const time=Math.max(0,Math.min(4.9,t)),row=poseAt(time);
 const a=applyCapture(actors[0].r,row,options.amount),b=applyCapture(actors[1].r,poseAt(Math.max(0,time-.35)),options.amount*.8);
 for(const actor of actors)if(actor.r.head)actor.r.head.scale.copy(actor.headRest).multiply(new T.Vector3(options.head,1,options.head));
 const ikA=solveArms(actors[0].r,row,options.amount),ikB=solveArms(actors[1].r,poseAt(Math.max(0,time-.35)),options.amount*.8);
 const fa=applyFace(actors[0].r,row.blendshapes,mouthAt(tracks[0],time)),fb=applyFace(actors[1].r,poseAt(Math.max(0,time-.35)).blendshapes,mouthAt(tracks[1],time));
 const cloth=actors.map((o,i)=>strand(time,new T.Vector3(o.group.position.x+.28,1.1,.21),i?-.8:1));
 strands.forEach((line,i)=>{line.visible=options.physics;line.geometry.attributes.position.array.set(cloth[i].points.flat());line.geometry.attributes.position.needsUpdate=true});
 humanGroup.visible=options.human;humanMixer.setTime(time);
 const state=physics(time);spheres.forEach((m,i)=>{m.visible=options.physics;m.position.fromArray(state.bodies[i])});
 const dist=options.camera==='close'?6.7:8.2,angle=options.camera==='orbit'?.17*Math.sin(time):0;
 cam.position.set(dist*Math.sin(angle),2.2,dist*Math.cos(angle));cam.lookAt(0,1.05,0);renderer.render(scene,cam);
 const boxes=actors.map(o=>{const box=new T.Box3().setFromObject(o.model);return {min:box.min.toArray(),max:box.max.toArray(),height:box.getSize(new T.Vector3()).y}});
 if(boxes.some(b=>!Number.isFinite(b.height)||b.height<.8||b.height>4))throw Error('Actor framing gate failed '+JSON.stringify(boxes));
 return {a,b,ikA,ikB,fa,fb,clothContacts:cloth.reduce((n,x)=>n+x.contacts,0),impacts:state.impacts,bodies:state.bodies,boxes};
}
const host=document.getElementById('preview');host.append(renderer.domElement);
renderer.domElement.style.width='100%';renderer.domElement.style.height='auto';
window.v64={draw,options,info:{actors:actors.length,links:actors[0].r.links.length,webgl2:renderer.capabilities.isWebGL2,humanClips:human.animations.length,propLoaded:true},frame(t){const state=draw(t);return {state,png:renderer.domElement.toDataURL('image/jpeg',.90).split(',')[1]}}};
let playing=false,origin=0;
const seek=document.getElementById('seek'),status=document.getElementById('status');
function update(t){seek.value=t;const q=draw(t);status.textContent='Ossos ativos: '+q.a.applied+' | IK: '+q.ikA.solved+' | Canais de entrada: '+q.fa.inputChannels+' | Impactos: '+q.impacts;}
seek.oninput=()=>{playing=false;update(+seek.value)};
document.getElementById('play').onclick=()=>{playing=!playing;origin=performance.now()-+seek.value*1000};
document.getElementById('strength').oninput=e=>{options.amount=+e.target.value;update(+seek.value)};
document.getElementById('head').oninput=e=>{options.head=+e.target.value;update(+seek.value)};
document.getElementById('camera').onchange=e=>{options.camera=e.target.value;update(+seek.value)};
document.getElementById('physics').onchange=e=>{options.physics=e.target.checked;update(+seek.value)};
document.getElementById('human').onchange=e=>{options.human=e.target.checked;update(+seek.value)};
document.getElementById('export').onclick=()=>{const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify({schema:'videira.studio-v64/1',...options,asset:'RobotExpressive',actors:2,duration:5,publication_authorized:false},null,2)],{type:'application/json'}));a.href=url;a.download='studio-v64.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),500)};
function tick(now){if(playing){const t=(now-origin)/1000%4.9;update(t)}requestAnimationFrame(tick)}update(0);requestAnimationFrame(tick);