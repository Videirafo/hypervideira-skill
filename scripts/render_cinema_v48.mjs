import puppeteer from 'puppeteer-core';
import {createServer} from 'node:http';
import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.dirname(fileURLToPath(import.meta.url));
const [planPath,assetPath,out,chrome]=process.argv.slice(2);
const p=JSON.parse(await readFile(planPath,'utf8')),asset=await readFile(assetPath);
const hash=x=>createHash('sha256').update(x).digest('hex');
if(p.schema!=='videira.cinema-v48/1'||p.frames!==900||p.fps!==30||p.width!==1080||p.height!==1920||p.shots.length!==6||hash(asset)!=='047f5e5fb3bb6d378bd1df16ca6137f2a596c99b3a1b5690b4020c05aaf6f319')throw Error('Invalid preview contract');
for(let i=0;i<6;i++)if(p.shots[i].start!==150*i||p.shots[i].end!==150*(i+1))throw Error('Invalid timeline');
await mkdir(out,{recursive:false});
const page='<!doctype html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script><script type="module" src="/stage.mjs"></script>';
const srv=createServer(async(req,res)=>{try{const u=req.url;if(u==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end(page)}if(u==='/asset.glb')return res.end(asset);if(u==='/stage.mjs'){res.setHeader('Content-Type','text/javascript');return res.end(await readFile(path.join(root,'stage_v48.mjs')))}if(!/^\/three\/(build|examples\/jsm)\/[A-Za-z0-9_./-]+\.js$/.test(u)||u.includes('..')){res.writeHead(404);return res.end()}res.setHeader('Content-Type','text/javascript');res.end(await readFile(path.join(root,'node_modules',u.slice(1))))}catch{res.writeHead(500).end()}});
await new Promise(r=>srv.listen(0,'127.0.0.1',r));
const url='http://127.0.0.1:'+srv.address().port,profile=await mkdtemp(path.join(tmpdir(),'videira-v48-'));
let browser;const hashes=[],shots=[];
try{
 browser=await puppeteer.launch({headless:true,executablePath:chrome,userDataDir:profile,args:['--disable-background-networking','--disable-extensions','--no-first-run'],timeout:30000});
 const tab=await browser.newPage();await tab.setViewport({width:1080,height:1920,deviceScaleFactor:1});await tab.setRequestInterception(true);tab.on('request',r=>r.url().startsWith(url+'/')||r.url()===url||r.url().startsWith('blob:')||r.url().startsWith('data:')?r.continue():r.abort());
 await tab.goto(url,{waitUntil:'networkidle0',timeout:30000});await tab.waitForFunction(()=>window.ready||window.failure,{timeout:30000});
 const failure=await tab.evaluate(()=>window.failure);if(failure)throw Error(failure);
 const info=await tab.evaluate(()=>window.info);console.log('ASSET_READY',JSON.stringify(info));
 for(const s of p.shots){
  await tab.evaluate(s=>window.setup(s),s);
  for(let i=s.start;i<s.end;i++){
   const f=await tab.evaluate(t=>window.frame(t), (i-s.start)/30);
   const b=Buffer.from(f,'base64');if(b.length<1000||b.length>2*1024*1024)throw Error('Frame size');
   await writeFile(path.join(out,String(i).padStart(6,'0')+'.jpg'),b,{flag:'wx'});hashes.push(hash(b));
  }
  shots.push(s.clip);console.log('SHOT_DONE',s.clip,hashes.length);
 }
 if(hashes.length!==900||new Set(hashes).size<890)throw Error('Incomplete or frozen sequence');
 await writeFile(path.join(out,'render-report.json'),JSON.stringify({frames:900,unique_frames:new Set(hashes).size,width:1080,height:1920,fps:30,asset_sha256:hash(asset),hashes,shots,info},null,2));console.log('RENDER_PASS',hashes.length);
}finally{if(browser)await browser.close();srv.close();await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200})}
