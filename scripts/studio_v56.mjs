import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {rig,applyCapture,sampleCapture,physics} from './retarget_v56.mjs';
const scene=new T.Scene();scene.background=new T.Color(0x142034);scene.fog=new T.Fog(0x142034,9,25);
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setPixelRatio(1);renderer.setSize(720,1280);renderer.toneMapping=T.ACESFilmicToneMapping;renderer.shadowMap.enabled=true;
const cam=new T.PerspectiveCamera(39,720/1280,.1,60);
const asset=await new GLTFLoader().loadAsync('/asset.glb');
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
const options={amount:.75,head:1,physics:true,camera:'wide'};
function draw(t){
 const time=Math.max(0,Math.min(4.9,t)),row=poseAt(time);
 const a=applyCapture(actors[0].r,row,options.amount),b=applyCapture(actors[1].r,poseAt(Math.max(0,time-.35)),options.amount*.8);
 for(const actor of actors)if(actor.r.head)actor.r.head.scale.copy(actor.headRest).multiply(new T.Vector3(options.head,1,options.head));
 const state=physics(time);spheres.forEach((m,i)=>{m.visible=options.physics;m.position.fromArray(state.bodies[i])});
 const dist=options.camera==='close'?6.7:8.2,angle=options.camera==='orbit'?.17*Math.sin(time):0;
 cam.position.set(dist*Math.sin(angle),2.2,dist*Math.cos(angle));cam.lookAt(0,1.05,0);renderer.render(scene,cam);
 const boxes=actors.map(o=>{const box=new T.Box3().setFromObject(o.model);return {min:box.min.toArray(),max:box.max.toArray(),height:box.getSize(new T.Vector3()).y}});
 if(boxes.some(b=>!Number.isFinite(b.height)||b.height<.8||b.height>4))throw Error('Actor framing gate failed '+JSON.stringify(boxes));
 return {a,b,impacts:state.impacts,bodies:state.bodies,boxes};
}
const host=document.getElementById('preview');host.append(renderer.domElement);
renderer.domElement.style.width='100%';renderer.domElement.style.height='auto';
window.v56={draw,options,info:{actors:actors.length,links:actors[0].r.links.length,webgl2:renderer.capabilities.isWebGL2},frame(t){const state=draw(t);return {state,png:renderer.domElement.toDataURL('image/jpeg',.90).split(',')[1]}}};
let playing=false,origin=0;
const seek=document.getElementById('seek'),status=document.getElementById('status');
function update(t){seek.value=t;const q=draw(t);status.textContent='Ossos ativos: '+q.a.applied+' | Expressões: '+q.a.mapped+' | Impactos: '+q.impacts;}
seek.oninput=()=>{playing=false;update(+seek.value)};
document.getElementById('play').onclick=()=>{playing=!playing;origin=performance.now()-+seek.value*1000};
document.getElementById('strength').oninput=e=>{options.amount=+e.target.value;update(+seek.value)};
document.getElementById('head').oninput=e=>{options.head=+e.target.value;update(+seek.value)};
document.getElementById('camera').onchange=e=>{options.camera=e.target.value;update(+seek.value)};
document.getElementById('physics').onchange=e=>{options.physics=e.target.checked;update(+seek.value)};
document.getElementById('export').onclick=()=>{const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify({schema:'videira.studio-v56/1',...options,asset:'RobotExpressive',actors:2,duration:5,publication_authorized:false},null,2)],{type:'application/json'}));a.href=url;a.download='studio-v56.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),500)};
function tick(now){if(playing){const t=(now-origin)/1000%4.9;update(t)}requestAnimationFrame(tick)}update(0);requestAnimationFrame(tick);