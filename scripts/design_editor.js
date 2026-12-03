/* Offline editor model. No browser dependencies or external assets. */
"use strict";
const MotionEditor = (() => {
  const props = ["x","y","width","height","opacity","rotation"];
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const object = v => v !== null && typeof v === "object" && !Array.isArray(v);
  const check = (ok,msg) => { if (!ok) throw new Error(msg); };
  const id = v => typeof v === "string" && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/.test(v);
  const num = v => typeof v === "number" && Number.isFinite(v) && Math.abs(v)<=1000000;
  const int = (v,a,b) => Number.isInteger(v) && v>=a && v<=b;
  const clone = v => JSON.parse(JSON.stringify(v));
  function validate(raw) {
    check(object(raw) && raw.version===1 && int(raw.fps,1,120), "Versão ou FPS inválido");
    check(object(raw.canvas) && int(raw.canvas.width,1,8192) && int(raw.canvas.height,1,8192), "Canvas inválido");
    const tokens=raw.tokens===undefined?{}:raw.tokens, assets=raw.assets===undefined?{}:raw.assets;
    check(object(tokens)&&object(assets)&&Object.keys(tokens).length<=1000&&Object.keys(assets).length<=1000,"Recursos inválidos");
    for(const [k,v] of Object.entries(tokens)) check(id(k)&&typeof v==="string"&&/^#[0-9a-fA-F]{6}$/.test(v),"Cor inválida");
    for(const [k,v] of Object.entries(assets)) check(id(k)&&object(v)&&["svg","png","mp4"].includes(v.kind)&&typeof v.sha256==="string"&&/^[0-9a-f]{64}$/.test(v.sha256),"Asset inválido");
    check(Array.isArray(raw.states)&&raw.states.length>=2&&raw.states.length<=500,"Keyframes inválidos");
    let previous=-1;
    const states=raw.states.map(s=>{
      check(object(s)&&int(s.frame,0,216000)&&s.frame>previous&&(previous>=0||s.frame===0),"Ordem dos frames inválida");
      previous=s.frame;
      check(Array.isArray(s.layers)&&s.layers.length<=200,"Camadas inválidas");
      const seen=new Set();
      const layers=s.layers.map(l=>{
        check(object(l)&&id(l.id)&&!seen.has(l.id),"ID inválido ou duplicado");
        seen.add(l.id);
        const g={};
        for(const p of props){g[p]=p==="rotation"&&!own(l,p)?0:l[p];check(num(g[p]),"Geometria inválida");}
        check(g.width>0&&g.height>0&&g.opacity>=0&&g.opacity<=1,"Dimensão/opacidade inválida");
        const token=l.token??null, asset=l.asset??null;
        check((token===null)!==(asset===null),"Escolha um token ou asset");
        check(token===null||(id(token)&&own(tokens,token)),"Token desconhecido");
        check(asset===null||(id(asset)&&own(assets,asset)),"Asset desconhecido");
        return {id:l.id,...g,token,asset};
      });
      return {frame:s.frame,layers};
    });
    return {version:1,fps:raw.fps,canvas:{width:raw.canvas.width,height:raw.canvas.height},
      tokens:clone(tokens),assets:Object.fromEntries(Object.entries(assets).map(([k,v])=>[k,{kind:v.kind,sha256:v.sha256}])),states};
  }
  function sample(p,f){
    check(int(f,0,p.states.at(-1).frame),"Frame inválido");
    const exact=p.states.find(s=>s.frame===f);
    if(exact)return clone(exact.layers);
    const i=p.states.findIndex(s=>s.frame>f), a=p.states[i-1], b=p.states[i];
    const t=(f-a.frame)/(b.frame-a.frame);
    const left=new Map(a.layers.map(l=>[l.id,l])), right=new Map(b.layers.map(l=>[l.id,l]));
    const out=[];
    for(const key of new Set([...left.keys(),...right.keys()])){
      const x=left.get(key),y=right.get(key);
      if(!x)out.push({...y,opacity:y.opacity*t});
      else if(!y)out.push({...x,opacity:x.opacity*(1-t)});
      else{
        const g=Object.fromEntries(props.map(k=>[k,x[k]+(y[k]-x[k])*t]));
        if(x.token===y.token&&x.asset===y.asset)out.push({...x,...g});
        else out.push({...x,...g,opacity:g.opacity*(1-t),variant:"out"},{...y,...g,opacity:g.opacity*t,variant:"in"});
      }
    }
    return out;
  }
  function edit(p,frame,layer,patch){
    const q=clone(p), s=q.states.find(s=>s.frame===frame);
    check(s,"Selecione um keyframe");
    const l=s.layers.find(l=>l.id===layer);check(l,"Camada inexistente");
    for(const k of props)if(own(patch,k))l[k]=patch[k];
    return validate(q);
  }
  function insert(p,f){
    check(int(f,1,216000)&&!p.states.some(s=>s.frame===f),"Keyframe já existe ou inválido");
    const q=clone(p), end=p.states.at(-1).frame;
    const layers=sample(p,Math.min(f,end));
    check(!layers.some(l=>l.variant),"Crossfade em curso: use outro frame");
    q.states.push({frame:f,layers});q.states.sort((a,b)=>a.frame-b.frame);
    return validate(q);
  }
  function removeFrame(p,f){check(f!==0,"Frame inicial obrigatório");const q=clone(p);q.states=q.states.filter(s=>s.frame!==f);return validate(q);}
  function changeLayer(p,f,key,action){
    const q=clone(p),s=q.states.find(s=>s.frame===f);check(s,"Selecione um keyframe");
    const i=s.layers.findIndex(l=>l.id===key);
    if(action==="add"){
      check(id(key)&&i<0,"ID inválido ou já usado");
      const token=Object.keys(q.tokens)[0];
      check(token,"Importe ao menos um token");
      s.layers.push({id:key,x:0,y:0,width:Math.min(100,q.canvas.width),height:Math.min(100,q.canvas.height),opacity:1,rotation:0,token});
    }else{
      check(i>=0,"Camada inexistente");
      if(action==="delete")s.layers.splice(i,1);
      else if(action==="up"&&i<s.layers.length-1)[s.layers[i],s.layers[i+1]]=[s.layers[i+1],s.layers[i]];
      else if(action==="down"&&i>0)[s.layers[i],s.layers[i-1]]=[s.layers[i-1],s.layers[i]];
      else check(action==="up"||action==="down","Ação inválida");
    }
    return validate(q);
  }
  function demo(){return validate({version:1,fps:30,canvas:{width:640,height:360},tokens:{blue:"#395BEF",pink:"#ED6293",dark:"#202535"},states:[
    {frame:0,layers:[{id:"background",x:0,y:0,width:640,height:360,opacity:1,token:"dark"},{id:"card",x:48,y:85,width:180,height:180,opacity:1,token:"blue"}]},
    {frame:60,layers:[{id:"background",x:0,y:0,width:640,height:360,opacity:1,token:"dark"},{id:"card",x:380,y:85,width:210,height:180,opacity:1,rotation:30,token:"pink"}]}
  ]});}
  return {props,validate,sample,edit,insert,removeFrame,changeLayer,demo};
})();
if(typeof module!=="undefined")module.exports=MotionEditor;
