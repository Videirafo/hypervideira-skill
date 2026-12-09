// Local preview renderer. Install pinned Three.js and Puppeteer Core in a private runtime.
import puppeteer from 'puppeteer-core';
import {createServer} from 'node:http';
import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.dirname(fileURLToPath(import.meta.url));
const [planPath,trackPath,out,chrome]=process.argv.slice(2);
if(!planPath||!trackPath||!out||!chrome)throw Error('plan track output browser required');
const p=JSON.parse(await readFile(planPath,'utf8')),track=JSON.parse(await readFile(trackPath,'utf8'));
if(p.schema!=='videira.cinema/1'||p.frames!==180||p.fps!==12||p.width!==540||p.height!==960||p.scenes.length!==3||track.length!==180)throw Error('Unsupported preview');
if(track.some(m=>!Array.isArray(m)||m.length!==3||m.some(x=>!Number.isFinite(x)||x<0||x>1)))throw Error('Invalid facial track');
const identity=createHash('sha256').update(JSON.stringify(Object.fromEntries(Object.entries(p.profile).sort(([a],[b])=>a.localeCompare(b))))).digest('hex');
if(identity!==p.identity_sha256)throw Error('Identity mismatch');
await mkdir(out,{recursive:false});
const page='<!doctype html><meta charset="utf-8"><style>body{margin:0}</style><script type="importmap">{"imports":{"three":"/three.module.js"}}</script><script type="module">import * as T from "three";import {buildStage} from "/scene.mjs";try{const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(540,960);r.setPixelRatio(1);r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.05;document.body.append(r.domElement);let s;window.setup=(env,profile,direction)=>{if(s)s.scene.traverse(o=>{o.geometry?.dispose();if(o.material){o.material.bumpMap?.dispose();o.material.dispose()}});s=buildStage(env,profile,direction);s.camera.aspect=540/960;s.camera.updateProjectionMatrix()};window.frame=(t,m)=>{s.sample(t,m[0]);s.mouth.morphTargetInfluences[0]=m[0];s.mouth.morphTargetInfluences[1]=m[1];s.mouth.morphTargetInfluences[2]=m[2];r.render(s.scene,s.camera);return {png:r.domElement.toDataURL("image/png").split(",")[1],triangles:r.info.render.triangles,webgl2:r.capabilities.isWebGL2}}}catch(e){window.failure=String(e)}</script>';
const files={'/three.module.js':'node_modules/three/build/three.module.js','/three.core.js':'node_modules/three/build/three.core.js','/scene.mjs':'studio_3d_pro.mjs'};
const srv=createServer(async(req,res)=>{try{if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');res.end(page);return}if(!Object.hasOwn(files,req.url)){res.writeHead(404).end();return}res.setHeader('Content-Type','text/javascript');res.end(await readFile(path.join(root,files[req.url])))}catch{res.writeHead(500).end()}});
await new Promise(r=>srv.listen(0,'127.0.0.1',r));
const url='http://127.0.0.1:'+srv.address().port;
const profile=await mkdtemp(path.join(tmpdir(),'videira-cinema-'));
let browser;const hashes=[],shots=[];
try{
 browser=await puppeteer.launch({headless:true,executablePath:chrome,userDataDir:profile,args:['--disable-background-networking','--disable-extensions','--no-first-run'],timeout:30000});
 const tab=await browser.newPage();await tab.setViewport({width:540,height:960,deviceScaleFactor:1});await tab.setRequestInterception(true);tab.on('request',r=>r.url().startsWith(url+'/')||r.url()===url?r.continue():r.abort());
 await tab.goto(url,{waitUntil:'networkidle0',timeout:30000});await tab.waitForFunction(()=>window.setup||window.failure,{timeout:30000});
 const failure=await tab.evaluate(()=>window.failure);if(failure)throw Error(failure);
 for(const s of p.scenes){
  await tab.evaluate((s,profile)=>window.setup(s.environment,profile,s.direction),s,p.profile);
  let triangles=0;
  for(let i=s.start;i<s.end;i++){
   const f=await tab.evaluate((t,m)=>window.frame(t,m),i/12,track[i]);
   if(!f.webgl2||f.triangles<100)throw Error('Invalid frame');
   const b=Buffer.from(f.png,'base64');if(b.length<1000||b.length>3*1024*1024)throw Error('Frame size');
   await writeFile(path.join(out,String(i).padStart(6,'0')+'.png'),b,{flag:'wx'});hashes.push(createHash('sha256').update(b).digest('hex'));triangles=f.triangles;
  }
  shots.push({id:s.id,environment:s.environment,direction:s.direction,triangles,identity_sha256:identity});
  console.log('SHOT_DONE',s.id,triangles);
 }
 if(hashes.length!==180||new Set(hashes).size<175)throw Error('Frozen/incomplete sequence');
 const report={frames:180,unique_frames:new Set(hashes).size,identity_sha256:identity,shots,frame_sha256:hashes,publication_authorized:false};
 await writeFile(path.join(out,'render-report.json'),JSON.stringify(report,null,2));console.log('RENDER_PASS',report.unique_frames);
}finally{if(browser)await browser.close();srv.close();await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200})}
