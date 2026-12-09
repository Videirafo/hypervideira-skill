import argparse,json,hashlib, mimetypes, re
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .intelligence_lab_v48 import inspect_glb
from .intelligence_lab_v16 import sha, require, write_json

EXTRA={
 "CesiumMan":("b7001eae ea8254bd44773bcd247e78696d94169388fbb2a1800fc69434e777d9".replace(" ",""),"CC-BY-4.0","Cesium","character"),
 "WaterBottle":("b337e526fd6a162013c2984aeec163f5fbb4f717252724dfc3f3458bd51df94b","CC0-1.0","Microsoft","prop"),
}
def catalog(asset,library=None):
    a=inspect_glb(asset)
    result={"schema":"videira.asset-catalog/1","assets":[dict(a,id="robot-expressive",kind="character",file="RobotExpressive.glb"),{"id":"collision-sphere","kind":"prop","source":"original procedural geometry","license":"project-original"},{"id":"studio-floor","kind":"environment","source":"original procedural geometry","license":"project-original"}]}
    if library:
        for name,(expected,license,credit,kind) in EXTRA.items():
            base=Path(library)/name;f=base/(name+".glb");lic=base/"LICENSE.md"
            require(f.is_file() and lic.is_file() and sha(f)==expected and license in lic.read_text(encoding="utf-8-sig"),"asset/license mismatch: "+name)
            result["assets"].append({"id":name,"kind":kind,"sha256":expected,"license":license,"credit":credit,"source":"https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/"+name,"file":name+"/"+name+".glb","license_file":name+"/LICENSE.md","render_tested":False,"trademark_rights_included":False})
    return result
def capture_meta(path):
    p=Path(path);require(p.is_file() and p.stat().st_size<=8*1024*1024,"capture size")
    data=json.loads(p.read_text(encoding="utf-8"))
    require(data.get("schema")=="videira.capture/1" and data.get("authorization")=="operator_attested" and 1<=len(data["frames"])<=450,"capture contract")
    last=-1
    for row in data["frames"]:
        require(type(row["timestamp_ms"]) is int and last<row["timestamp_ms"]<=30000,"timestamp");last=row["timestamp_ms"]
        require(isinstance(row["body"],list) and len(row["body"]) in (0,33) and isinstance(row["blendshapes"],dict),"capture row")
        for joint in row["body"]:
            require(all(type(joint[k]) in (int,float) and abs(joint[k])<=20 for k in ("x","y","z")) and 0<=joint["visibility"]<=1,"joint")
        require(all(type(v) in (int,float) and 0<=v<=1 for v in row["blendshapes"].values()),"blendshape")
    return data
def validate_mouth(path):
    tracks=json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(tracks,list) and len(tracks)==2,"two tracks")
    for t in tracks:
        require(isinstance(t["cues"],list) and 0<len(t["cues"])<=300,"cues")
        last=0
        for c in t["cues"]:
            require(last<=c["start"]<c["end"]<=5.01 and c["value"] in "ABCDEFGHX" and len(c["value"])==1,"cue timeline");last=c["end"]
    return tracks
def serve(asset,capture,three,port,body=None,library=None,mouth=None,audio=None):
    catalog(asset,library);capture_meta(capture);capture_meta(body or capture);validate_mouth(mouth); require(Path(audio).is_file() and Path(audio).stat().st_size<=2000000,'audio required')
    scripts=Path(__file__).resolve().parent;three=Path(three).resolve(strict=True)
    paths={"/":scripts/"studio_v72.html","/studio_v72.mjs":scripts/"studio_v72.mjs","/humanoid_v72.mjs":scripts/"humanoid_v72.mjs","/fabric_pbr_v70.mjs":scripts/"fabric_pbr_v70.mjs","/dialogue.wav":Path(audio),"/motion_v64.mjs":scripts/"motion_v64.mjs","/retarget_v56.mjs":scripts/"retarget_v56.mjs","/asset.glb":Path(asset),"/capture.json":Path(capture),"/body.json":Path(body or capture),"/mouth.json":Path(mouth),"/human.glb":Path(library)/"CesiumMan/CesiumMan.glb","/prop.glb":Path(library)/"WaterBottle/WaterBottle.glb"}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host") not in (f"127.0.0.1:{port}",f"localhost:{port}"):self.send_error(403);return
            target=paths.get(self.path)
            if target is None and re.fullmatch(r"/three/(build|examples/jsm)/[a-zA-Z0-9_./-]+\.js",self.path) and ".." not in self.path:
                target=(three/self.path[len("/three/"):]).resolve()
                if not target.is_relative_to(three):target=None
            if target is None or not target.is_file():self.send_error(404);return
            data=target.read_bytes();ct="text/javascript" if target.suffix in (".js",".mjs") else "application/json" if target.suffix==".json" else "audio/wav" if target.suffix==".wav" else "model/gltf-binary" if target.suffix==".glb" else "text/html; charset=utf-8"
            self.send_response(200);self.send_header("Content-Type",ct);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' blob:; media-src 'self' blob:; worker-src 'self' blob:; object-src 'none'");self.end_headers();self.wfile.write(data)
    print(f"http://127.0.0.1:{port}",flush=True);ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
def main():
    a=argparse.ArgumentParser();a.add_argument("command",choices=["serve","catalog"]);a.add_argument("--asset",required=True);a.add_argument("--capture");a.add_argument("--three");a.add_argument("--body");a.add_argument("--port",type=int,default=8877);a.add_argument("--output");a.add_argument("--library",required=True);a.add_argument("--mouth");a.add_argument("--audio");x=a.parse_args()
    if x.command=="serve":serve(x.asset,x.capture,x.three,x.port,x.body,x.library,x.mouth,x.audio)
    else:write_json(x.output,catalog(x.asset,x.library))
if __name__=="__main__":main()