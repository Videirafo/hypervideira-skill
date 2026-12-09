// Local-only Chrome DevTools wait for the trusted render page.
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
const profile=process.argv[2], deadline=Date.now()+90000;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let ws,seq=0;const pending=new Map();
try{
 let port;
 while(Date.now()<deadline){try{port=Number((await readFile(join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0]);if(port>0)break}catch{}await sleep(200)}
 if(!port)throw Error('Chrome debugging port unavailable');
 let target;
 while(Date.now()<deadline){try{const pages=await fetch('http://127.0.0.1:'+port+'/json/list').then(r=>r.json());target=pages.find(x=>x.type==='page'&&x.url.startsWith('http://127.0.0.1:'));if(target)break}catch{}await sleep(200)}
 if(!target)throw Error('Trusted render page unavailable');
 const url=new URL(target.webSocketDebuggerUrl);if(!['127.0.0.1','localhost'].includes(url.hostname))throw Error('Nonlocal debugging endpoint');
 ws=new WebSocket(url);await new Promise((r,j)=>{ws.addEventListener('open',r,{once:true});ws.addEventListener('error',j,{once:true})});
 ws.addEventListener('message',event=>{const x=JSON.parse(event.data);const cb=pending.get(x.id);if(cb){pending.delete(x.id);x.error?cb.reject(Error(x.error.message)):cb.resolve(x.result)}});
 const call=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}))});
 let done=false;
 while(Date.now()<deadline){const r=await call('Runtime.evaluate',{expression:"document.getElementById('result')?.textContent",returnByValue:true});const s=r.result?.value;if(s&&s!=='PENDING'){JSON.parse(s);process.stdout.write(s);done=true;break}await sleep(250)}
 if(!done)throw Error('Render result timeout');
 try{ws.send(JSON.stringify({id:++seq,method:'Browser.close'}))}catch{}
}catch(e){console.error(String(e));process.exitCode=1}finally{ws?.close()}
