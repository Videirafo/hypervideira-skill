"""Use a private numerical overlay for the Kaggle V67 probe without replacing CUDA."""
import os,subprocess,sys
from pathlib import Path
def main():
    root=Path("/kaggle/temp")
    if not root.is_dir():raise RuntimeError("Kaggle runtime required")
    target=root/"videira-numerics"
    subprocess.run([sys.executable,"-m","pip","install","--target",str(target),"--no-deps","--only-binary=:all:","numpy==2.2.6","scipy==1.15.3"],check=True,timeout=180)
    env=dict(os.environ,PYTHONPATH=str(target)+os.pathsep+os.environ.get("PYTHONPATH",""))
    subprocess.run([sys.executable,"-c","import numpy,numpy.ma,scipy,trimesh; assert numpy.__version__=='2.2.6' and scipy.__version__=='1.15.3'; print('NUMERIC_PASS',numpy.__version__,scipy.__version__)"],env=env,check=True,timeout=60)
    subprocess.run([sys.executable,"-u",str(Path(__file__).with_name("kaggle_v67_probe.py"))],env=env,check=True,timeout=900)
if __name__=="__main__":main()
