/* DOM adapter; project data is never evaluated or inserted as HTML. */
"use strict";
(() => {
  const M=MotionEditor, $=id=>document.getElementById(id);
  let project=M.demo(), frame=0, layer="card", playing=false, raf=0, epoch=0, origin=0;
  const cv=$("preview"), ctx=cv.getContext("2d");
  const status=s=>{$("status").textContent=s;};
  const end=()=>project.states.at(-1).frame;
  const current=()=>project.states.find(s=>s.frame===frame);
  const selected=()=>current()?.layers.find(l=>l.id===layer);
  function draw(){
    const scale=Math.min(1,960/Math.max(project.canvas.width,project.canvas.height));
    const w=Math.max(1,Math.round(project.canvas.width*scale)),h=Math.max(1,Math.round(project.canvas.height*scale));
    if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}
    ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,w,h);
    ctx.scale(w/project.canvas.width,h/project.canvas.height);
    for(const l of M.sample(project,frame)){
      ctx.save();ctx.globalAlpha=l.opacity;
      ctx.translate(l.x+l.width/2,l.y+l.height/2);ctx.rotate((l.rotation%360)*Math.PI/180);
      ctx.fillStyle=l.token!==null?project.tokens[l.token]:"#565e72";
      ctx.fillRect(-l.width/2,-l.height/2,l.width,l.height);
      if(l.asset!==null){ctx.fillStyle="#ffffff";ctx.font="12px sans-serif";ctx.fillText(l.asset,-l.width/2+4,0,l.width);}
      if(!playing&&l.id===layer){ctx.globalAlpha=1;ctx.strokeStyle="#fff";ctx.lineWidth=2/scale;ctx.strokeRect(-l.width/2,-l.height/2,l.width,l.height);}
      ctx.restore();
    }
    $("timeline").max=end();$("timeline").value=frame;
    $("time").textContent="Frame "+frame+" / "+end()+" · "+(frame/project.fps).toFixed(2)+" s";
  }
  function btn(label,fn,active=false){const b=document.createElement("button");b.textContent=label;b.className=active?"selected":"";b.addEventListener("click",fn);return b;}
  function refresh(){
    draw();const s=current();
    $("keys").replaceChildren(...project.states.map(k=>btn(String(k.frame),()=>seek(k.frame),k.frame===frame)));
    $("layers").replaceChildren(...(s?.layers??[]).slice().reverse().map(l=>btn(l.id,()=>{layer=l.id;refresh();},l.id===layer)));
    $("fields").replaceChildren();
    const l=selected();
    for(const p of M.props){
      const label=document.createElement("label"),input=document.createElement("input");
      label.textContent=({x:"Posição X",y:"Posição Y",width:"Largura",height:"Altura",opacity:"Opacidade",rotation:"Rotação"})[p];
      input.type="number";input.step=p==="opacity"?"0.01":"any";input.disabled=!l||playing;input.value=l?l[p]:"";
      input.addEventListener("change",()=>act(()=>{if(input.value.trim()==="")throw Error("Informe um número");return M.edit(project,frame,layer,{[p]:Number(input.value)});}));
      label.append(input);$("fields").append(label);
    }
    $("insert").disabled=!!s||playing;$("remove").disabled=!s||frame===0||project.states.length<=2||playing;
    for(const k of ["add","delete","up","down"])$(k).disabled=playing||!s||(k!=="add"&&!l);
    $("append").disabled=playing;
  }
  function stop(){playing=false;cancelAnimationFrame(raf);$("play").textContent="Reproduzir";}
  function seek(f){stop();frame=Math.max(0,Math.min(end(),f));refresh();}
  function act(fn){stop();try{project=fn();frame=Math.min(frame,end());status("Alteração aplicada.");}catch(e){status(e.message);}refresh();}
  $("timeline").addEventListener("input",()=>seek(Number($("timeline").value)));
  $("play").addEventListener("click",()=>{
    if(playing){stop();refresh();return;}
    if(frame===end())frame=0;playing=true;origin=frame;epoch=performance.now();$("play").textContent="Pausar";refresh();
    const tick=now=>{if(!playing)return;frame=Math.min(end(),origin+Math.floor((now-epoch)*project.fps/1000));draw();if(frame===end()){stop();refresh();}else raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);
  });
  $("stop").addEventListener("click",()=>seek(0));
  $("insert").addEventListener("click",()=>act(()=>M.insert(project,frame)));
  $("append").addEventListener("click",()=>{const f=Number($("newFrame").value);act(()=>{const q=M.insert(project,f);frame=f;return q;});});
  $("remove").addEventListener("click",()=>act(()=>M.removeFrame(project,frame)));
  $("add").addEventListener("click",()=>{const k=$("layerId").value;act(()=>{const q=M.changeLayer(project,frame,k,"add");layer=k;return q;});});
  for(const k of ["delete","up","down"])$(k).addEventListener("click",()=>act(()=>M.changeLayer(project,frame,layer,k)));
  $("import").addEventListener("change",async e=>{
    const file=e.target.files[0];if(!file)return;
    try{if(file.size>8*1024*1024)throw Error("Arquivo acima de 8 MiB");const raw=JSON.parse(await file.text());if((raw.overlays!==undefined&&(!Array.isArray(raw.overlays)||raw.overlays.length))||(raw.worlds!==undefined&&(!Array.isArray(raw.worlds)||raw.worlds.length))||(raw.shots!==undefined&&(!Array.isArray(raw.shots)||raw.shots.length))||(raw.performances!==undefined&&(!Array.isArray(raw.performances)||raw.performances.length))||raw.voiceMotion===true||raw.sprite!=null)throw Error("Projeto audiovisual avançado: use o Motion Pro para preservar textos e cenários.");const q=M.validate(raw.storyboard??raw);stop();project=q;frame=0;layer=q.states[0].layers.at(-1)?.id??"";status("Projeto importado. Preserve a origem separadamente.");refresh();}
    catch(err){status("Importação rejeitada: "+err.message);}finally{e.target.value="";}
  });
  $("export").addEventListener("click",()=>{
    const data=JSON.stringify(M.validate(project),null,2);
    const url=URL.createObjectURL(new Blob([data],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="storyboard-editado.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status("Exportação solicitada ao navegador.");
  });
  refresh();
})();