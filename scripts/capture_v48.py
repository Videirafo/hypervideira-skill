"""Local consent-gated body and face capture. No cloud inference or identity matching."""
import argparse, json, math
from pathlib import Path
from .intelligence_lab_v16 import require, check_file, sha, write_json
from .intelligence_lab_v32 import reference_receipt

def profile(reference, approved=False, **sliders):
    receipt=reference_receipt(reference,approved)
    allowed={"head_width","head_height","eye_spacing","jaw_width","nose_scale"}
    require(set(sliders)<=allowed,"unknown slider")
    values={k:float(sliders.get(k,1.0)) for k in sorted(allowed)}
    require(all(math.isfinite(v) and .75<=v<=1.25 for v in values.values()),"slider out of range")
    return {"schema":"videira.manual-face-profile/1","reference":receipt,"sliders":values,"method":"manual_artist_parameters","likeness_verified":False}

def capture(video,pose_model,face_model,approved=False,max_seconds=10,sample_fps=10):
    require(approved is True,"explicit authorization of source required")
    require(type(max_seconds) is int and 1<=max_seconds<=30 and type(sample_fps) is int and 1<=sample_fps<=15,"capture limits")
    video=check_file(video,128*1024*1024);require(video.suffix.lower() in (".mp4",".mov",".mkv",".avi"),"local video required")
    pose_model=check_file(pose_model,64*1024*1024);face_model=check_file(face_model,64*1024*1024)
    import cv2, mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    cap=cv2.VideoCapture(str(video))
    if not cap.isOpened():raise ValueError("video decode failed")
    fps=cap.get(cv2.CAP_PROP_FPS)
    require(math.isfinite(fps) and 1<=fps<=120,"source fps")
    rows=[];last=-1;seen=0
    pose_options=vision.PoseLandmarkerOptions(base_options=python.BaseOptions(model_asset_path=str(pose_model)),running_mode=vision.RunningMode.VIDEO,num_poses=1)
    face_options=vision.FaceLandmarkerOptions(base_options=python.BaseOptions(model_asset_path=str(face_model)),running_mode=vision.RunningMode.VIDEO,num_faces=1,output_face_blendshapes=True)
    try:
        with vision.PoseLandmarker.create_from_options(pose_options) as pose,vision.FaceLandmarker.create_from_options(face_options) as face:
            for i in range(math.ceil(max_seconds*fps)):
                ok,bgr=cap.read()
                if not ok:break
                t=i/fps;slot=int(t*sample_fps)
                if slot==seen and rows:continue
                seen=slot;ts=round(t*1000)
                if ts<=last:continue
                last=ts
                if max(bgr.shape[:2])>960:
                    scale=960/max(bgr.shape[:2]);bgr=cv2.resize(bgr,None,fx=scale,fy=scale)
                im=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
                a=pose.detect_for_video(im,ts);b=face.detect_for_video(im,ts)
                body=[{"x":round(float(v.x),5),"y":round(float(v.y),5),"z":round(float(v.z),5),"visibility":round(float(v.visibility or 0),4)} for v in a.pose_world_landmarks[0]] if a.pose_world_landmarks else []
                blend={c.category_name:round(float(c.score),5) for c in b.face_blendshapes[0]} if b.face_blendshapes else {}
                rows.append({"timestamp_ms":ts,"body":body,"blendshapes":blend})
    finally:cap.release()
    require(rows,"no decoded frames")
    return {"schema":"videira.capture/1","source_sha256":sha(video),"pose_model_sha256":sha(pose_model),"face_model_sha256":sha(face_model),"authorization":"operator_attested","sample_fps":sample_fps,"frames":rows,"body_frames":sum(bool(x["body"]) for x in rows),"face_frames":sum(bool(x["blendshapes"]) for x in rows),"retargeted":False,"review":"PENDING"}

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["capture","profile"]);p.add_argument("--input",required=True);p.add_argument("--output",required=True);p.add_argument("--pose");p.add_argument("--face");p.add_argument("--approve-source",action="store_true");p.add_argument("--seconds",type=int,default=10);p.add_argument("--fps",type=int,default=10)
    for name in ("head-width","head-height","eye-spacing","jaw-width","nose-scale"):p.add_argument("--"+name,type=float,default=1.0)
    a=p.parse_args()
    r=capture(a.input,a.pose,a.face,a.approve_source,a.seconds,a.fps) if a.command=="capture" else profile(a.input,a.approve_source,**{k:getattr(a,k) for k in ("head_width","head_height","eye_spacing","jaw_width","nose_scale")})
    write_json(a.output,r);print(json.dumps({k:v for k,v in r.items() if k!="frames"},ensure_ascii=True))
if __name__=="__main__":main()
