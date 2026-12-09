import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
try{
const gltf=await new GLTFLoader().loadAsync('/asset.glb');
const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
r.setSize(1080,1920);r.setPixelRatio(1);r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.12;document.body.style.margin='0';document.body.append(r.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x101b30);scene.fog=new T.FogExp2(0x101b30,.045);
const camera=new T.PerspectiveCamera(34,9/16,.1,100);
const hero=new T.Group();scene.add(hero);hero.add(gltf.scene);
const box=new T.Box3().setFromObject(gltf.scene),size=box.getSize(new T.Vector3()),center=box.getCenter(new T.Vector3());const scale=2.4/size.y;
gltf.scene.scale.setScalar(scale);gltf.scene.position.set(-center.x*scale,-box.min.y*scale,-center.z*scale);
const mixer=new T.AnimationMixer(gltf.scene);let action,shot;
let skins=0,morphs=0;const faces=[];gltf.scene.traverse(o=>{if(o.isSkinnedMesh)skins++;if(o.morphTargetInfluences){morphs+=o.morphTargetInfluences.length;faces.push(o)}});
const floor=new T.Mesh(new T.CircleGeometry(15,80),new T.MeshStandardMaterial({color:0x263850,roughness:.82}));floor.rotation.x=-Math.PI/2;floor.position.y=-.035;scene.add(floor);
const platform=new T.Mesh(new T.CylinderGeometry(1.75,1.85,.16,64),new T.MeshStandardMaterial({color:0x182b44,metalness:.55,roughness:.34}));platform.position.y=-.09;scene.add(platform);
const rimMat=new T.MeshStandardMaterial({color:0x62d5ff,emissive:0x32b7ee,emissiveIntensity:1.5});
const ring=new T.Mesh(new T.TorusGeometry(1.71,.025,8,80),rimMat);ring.rotation.x=-Math.PI/2;ring.position.y=.005;scene.add(ring);
for(let i=0;i<11;i++){const m=new T.Mesh(new T.BoxGeometry(.12,3.4,.18),new T.MeshStandardMaterial({color:0x23344a,metalness:.2}));m.position.set((i-5)*.48,1.7,-3.3);scene.add(m)}
const key=new T.DirectionalLight(0xffdfb5,3.1);key.position.set(4,5,5);scene.add(key);scene.add(new T.HemisphereLight(0xcbe7ff,0x443049,1.75));const fill=new T.DirectionalLight(0x8baaff,1.4);fill.position.set(-4,2,2);scene.add(fill);const rim=new T.DirectionalLight(0x4bcfff,3);rim.position.set(0,3,-3);scene.add(rim);
const pos=new Float32Array(100*3);for(let i=0;i<100;i++){pos[i*3]=Math.sin(i*2.399)*5;pos[i*3+1]=.3+(i%19)*.19;pos[i*3+2]=-2.8+(i%7)*.32}
const pg=new T.BufferGeometry();pg.setAttribute('position',new T.BufferAttribute(pos,3));const pts=new T.Points(pg,new T.PointsMaterial({color:0x8ddfff,size:.025,transparent:true,opacity:.6}));scene.add(pts);
const overlay=new T.Scene(),oc=new T.Camera();const shade=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 v;void main(){float a=smoothstep(.30,.73,length(v-.5))*.36;gl_FragColor=vec4(.01,.02,.04,a);}'}));overlay.add(shade);r.autoClear=false;
window.setup=s=>{shot=s;if(action)action.stop();const clip=gltf.animations.find(c=>c.name===s.clip);if(!clip)throw Error('Missing '+s.clip);action=mixer.clipAction(clip);action.reset().play();rimMat.color.set(s.color);rimMat.emissive.set(s.color);rim.color.set(s.color);};
window.frame=t=>{mixer.setTime(t);hero.rotation.y=.14*Math.sin(t*.8);for(const o of faces){const d=o.morphTargetDictionary||{};for(const [n,i] of Object.entries(d)){if(/happy/i.test(n))o.morphTargetInfluences[i]=.25+.2*Math.sin(t*1.5)}}const dist=shot.shot==='wide'?7.8:shot.shot==='medium'?6.4:7.1;const a=shot.shot==='orbit'?.4*Math.sin(t*.6):.12*Math.sin(t*.5);camera.position.set(dist*Math.sin(a),1.65+.1*Math.cos(t),dist*Math.cos(a));camera.lookAt(0,1.2,0);pts.rotation.y=t*.06;r.clear();r.render(scene,camera);r.clearDepth();r.render(overlay,oc);return r.domElement.toDataURL('image/jpeg',.88).split(',')[1]};
window.info={skins,morphs,animations:gltf.animations.map(c=>c.name),webgl2:r.capabilities.isWebGL2};if(!skins||!r.capabilities.isWebGL2)throw Error('Rig or WebGL2 absent');window.ready=true;
}catch(e){window.failure=String(e)}
