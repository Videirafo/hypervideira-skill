"""Render trusted original Three.js stage in sandboxed local Chromium.

Only bundled generated code and reviewed public Three.js package are staged.
No remote browser or user project inputs; no no-sandbox option.
"""
import argparse
import base64
import hashlib
import html
import ipaddress
from urllib.parse import urlunsplit
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from .design_to_motion import require,integer
from .character_profile import normalize,identity,direction as normalize_direction

def render_frames(package,output,width=360,height=640,fps=12,seconds=2,environment="studio",browser="google-chrome",sandbox_user=None,mouth=None,start_frame=0,profile=None,direction=None,stage_variant="classic",visemes=None):
    require(stage_variant in ("classic","pro","dual-v40","dual-v50","dual-v60","dual-v70"),"invalid stage variant")
    stage_file=Path(__file__).with_name({"classic":"studio_3d.mjs","pro":"studio_3d_pro.mjs","dual-v40":"studio_dual_v40.mjs","dual-v50":"studio_dual_v50.mjs","dual-v60":"studio_dual_v60.mjs","dual-v70":"studio_dual_v70.mjs"}[stage_variant])
    profile=normalize(profile) if profile is not None else None
    direction=normalize_direction(direction) if direction is not None else None
    start_frame=integer(start_frame,0,3600)
    width=integer(width,160,1920);height=integer(height,160,1920);fps=integer(fps,8,30);seconds=integer(seconds,1,6)
    require(width*height<=1920*1080 and width%2==height%2==0 and width*height*fps*seconds<=130_000_000,"preview budget exceeded")
    require(environment in ("studio","forest","city"),"invalid scene")
    require(mouth is None or isinstance(mouth,list) and len(mouth)==fps*seconds and all(type(x) in (int,float) and 0<=x<=1 for x in mouth),"invalid mouth envelope")
    require(visemes is None or stage_variant in ("dual-v50","dual-v60","dual-v70") and isinstance(visemes,list) and len(visemes)==fps*seconds and all(v in ("closed","A","E","O","F","neutral") for v in visemes),"invalid visemes")
    package=Path(package).resolve(strict=True);out=Path(output).absolute()
    require(not out.exists() and out.parent.is_dir(),"new output directory required")
    require(json.loads((package/"package.json").read_text())["version"]=="0.180.0","reviewed Three.js version required")
    with tempfile.TemporaryDirectory(prefix="studio-webgl-") as folder:
        root=Path(folder)
        # Root only stages this original fixture. Browser runs with reduced privileges.
        browser_args={}
        if hasattr(os,"geteuid") and os.geteuid()==0:
            require(sandbox_user is not None,"root needs explicit unprivileged sandbox user")
            import pwd
            u=pwd.getpwnam(sandbox_user);require(u.pw_uid!=0,"non-root user required")
            browser_args=dict(user=u.pw_uid,group=u.pw_gid,extra_groups=[])
        root.chmod(0o755);browser_profile=root/"profile";browser_profile.mkdir(mode=0o700)
        if browser_args:os.chown(browser_profile,browser_args["user"],browser_args["group"])
        site=root/"site";site.mkdir(mode=0o755)
        for name in ("three.module.js","three.core.js"):shutil.copyfile(package/"build"/name,site/name)
        shutil.copyfile(stage_file,site/"scene.mjs")
        if stage_variant in ("dual-v40","dual-v50","dual-v60","dual-v70"):shutil.copyfile(Path(__file__).with_name("studio_3d_pro.mjs"),site/"studio_3d_pro.mjs")
        if stage_variant=="dual-v70":
            for name in ("studio_dual_v60.mjs","face52_v70.mjs","cloth_v70.mjs"):shutil.copyfile(Path(__file__).with_name(name),site/name)
        config=json.dumps(dict(width=width,height=height,fps=fps,frames=fps*seconds,environment=environment,start=start_frame,profile=profile,direction=direction,mouth=mouth or [0]*(fps*seconds),visemes=visemes or ["closed"]*(fps*seconds)))
        page="""<!doctype html><meta charset="utf-8"><pre id="result">PENDING</pre>
<script>window.addEventListener("error",e=>{document.getElementById("result").textContent=JSON.stringify({error:e.message||"module load error"})},true);window.addEventListener("unhandledrejection",e=>{document.getElementById("result").textContent=JSON.stringify({error:String(e.reason)})});</script>
<script type="importmap">{"imports":{"three":"./three.module.js"}}</script>
<script type="module">
import * as T from "three";import {buildStage} from "./scene.mjs";
const c=CONFIG;try{
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:"low-power"});
renderer.setSize(c.width,c.height);renderer.setPixelRatio(1);renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.03;
const b=buildStage(c.environment,c.profile,c.direction);b.camera.aspect=c.width/c.height;b.camera.updateProjectionMatrix();
const frames=[];for(let i=0;i<c.frames;i++){b.sample((c.start+i)/c.fps,c.mouth[i],c.visemes[i]);renderer.render(b.scene,b.camera);frames.push(renderer.domElement.toDataURL("image/png").split(",")[1])}
const gl=renderer.getContext();document.getElementById("result").textContent=JSON.stringify({webgl2:renderer.capabilities.isWebGL2,frames,triangles:renderer.info.render.triangles,calls:renderer.info.render.calls,glVersion:gl.getParameter(gl.VERSION),stageState:b.state||null});
}catch(e){document.getElementById("result").textContent=JSON.stringify({error:String(e)})}
</script>""".replace("CONFIG",config)
        (site/"index.html").write_text(page,encoding="utf-8")
        for f in site.iterdir():f.chmod(0o644)
        class Quiet(SimpleHTTPRequestHandler):
            extensions_map={**SimpleHTTPRequestHandler.extensions_map,".mjs":"text/javascript",".js":"text/javascript",".html":"text/html; charset=utf-8"}
            def log_message(self,*args):pass
        server=ThreadingHTTPServer((str(ipaddress.IPv4Address(0x7f000001)),0),partial(Quiet,directory=str(site)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=urlunsplit(("http",str(server.server_address[0])+":"+str(server.server_port),"/index.html","",""))
            args=[browser,"--headless","--disable-background-networking","--no-first-run","--disable-extensions","--use-angle=swiftshader","--user-data-dir="+str(browser_profile),"--virtual-time-budget=60000","--dump-dom",url]
            env={"HOME":str(browser_profile),"PATH":os.environ.get("PATH",""),"LANG":"C.UTF-8"}
            if os.name=="nt":
                allowed={"SYSTEMROOT","WINDIR","SYSTEMDRIVE","PATHEXT","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","USERNAME","COMSPEC","PROGRAMFILES","PROGRAMFILES(X86)","PROGRAMDATA"}
                env.update({k:v for k,v in os.environ.items() if k.upper() in allowed})
            if os.name=="nt":
                args=[a for a in args if a!="--dump-dom" and not a.startswith("--virtual-time-budget=")]
                args[-1:-1]=["--remote-debugging-address=127.0.0.1","--remote-debugging-port=0"]
                node=shutil.which("node");require(node,"Node 24 required on Windows")
                with (root/"chrome-stderr.log").open("wb") as log:
                    proc=subprocess.Popen(args,cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=log)
                    try:
                        r=subprocess.run([node,str(Path(__file__).with_name("chrome_result_v70.mjs")),str(browser_profile)],cwd=root,env=env,capture_output=True,encoding="utf-8",errors="replace",timeout=100)
                    finally:
                        try:proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=10)
            else:r=subprocess.run(args,cwd=root,env=env,capture_output=True,encoding="utf-8",errors="replace",timeout=110,**browser_args)
        finally:server.shutdown();server.server_close();thread.join()
        if os.name=="nt":
            require(r.returncode==0,"Chrome result failed: "+r.stderr[-500:]);result=json.loads(r.stdout)
        else:
            match=re.search(r'<pre id="result">(.*?)</pre>',r.stdout,re.S)
            require(r.returncode==0 and match is not None,"sandboxed Chrome render failed: "+r.stderr[-500:])
            result=json.loads(html.unescape(match.group(1)))
        require("error" not in result,"WebGL fixture failed: "+str(result.get("error",""))[:160])
        require(result.get("webgl2") is True and len(result["frames"])==fps*seconds and result["triangles"]>100,"invalid WebGL output")
        from PIL import Image
        import io
        hashes=[]
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage=Path(tmp)
            for i,encoded in enumerate(result["frames"]):
                raw=base64.b64decode(encoded,validate=True)
                require(len(raw)<=width*height*5+65536,"PNG budget exceeded")
                with Image.open(io.BytesIO(raw)) as im:
                    require(im.size==(width,height) and im.format=="PNG","frame mismatch")
                    im.load();rgb=im.convert("RGB")
                    require(max(b-a for a,b in rgb.getextrema())>25,"blank frame")
                hashes.append(hashlib.sha256(raw).hexdigest())
                (stage/f"{i:06d}.png").write_bytes(raw)
            require(len(set(hashes))>1,"frozen WebGL frame sequence")
            out.mkdir()
            for f in stage.iterdir():os.link(f,out/f.name)
        report={"stage_variant":stage_variant,"webgl2":True,"sandbox_disabled":False,"width":width,"height":height,"fps":fps,"frames":len(hashes),"start_frame":start_frame,"identity_sha256":identity(profile) if profile is not None else None,"direction":direction,"mouth_mode":"synthesis_visemes" if visemes is not None else "clean_amplitude" if mouth is not None else "none","environment":environment,"scene_sha256":hashlib.sha256(stage_file.read_bytes()).hexdigest(),"package_sha256":hashlib.sha256((package/"build/three.module.js").read_bytes()+(package/"build/three.core.js").read_bytes()).hexdigest(),"unique_frames":len(set(hashes)),"triangles":result["triangles"],"draw_calls":result["calls"],"frame_sha256":hashes,"stage_state":result.get("stageState"),"publication_authorized":False}
        (out/"report.json").write_text(json.dumps(report,indent=2));return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("package",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--width",type=int,default=360);p.add_argument("--height",type=int,default=640);p.add_argument("--fps",type=int,default=12);p.add_argument("--seconds",type=int,default=2)
    p.add_argument("--environment",choices=["studio","forest","city"],default="studio");p.add_argument("--start-frame",type=int,default=0);p.add_argument("--sandbox-user");p.add_argument("--browser",default="google-chrome")
    a=p.parse_args();print(json.dumps(render_frames(a.package,a.output,a.width,a.height,a.fps,a.seconds,a.environment,a.browser,a.sandbox_user,start_frame=a.start_frame),indent=2))
if __name__=="__main__":main()