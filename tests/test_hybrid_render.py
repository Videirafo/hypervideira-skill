import shutil
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from scripts.hybrid_render import Ledger,compile_job,choose_worker,run_one,assemble

REV="a"*64

def source():
    return {"version":1,"fps":12,"canvas":{"width":100,"height":80},
            "tokens":{"blue":"#3355FF"},"states":[{"frame":0,"layers":[]},
            {"frame":29,"layers":[]}]}


class HybridRenderTests(unittest.TestCase):
    def test_full_hd_plan_and_worker_selection(self):
        s=source();s["canvas"]={"width":1080,"height":1920};s["states"][1]["frame"]=359
        p,segments,job=compile_job(s,REV)
        self.assertEqual(segments[-1][1],360)
        s["fps"]=60
        _,segments60,_=compile_job(s,REV)
        self.assertTrue(all(a%60==0 for a,b in segments60))
        self.assertTrue(all((b-a)*1080*1920*3<=512*1024*1024 for a,b in segments))
        worker={"id":"pc","free_bytes":2**30,"ram_bytes":2**30,"benchmark_fps":20,
                "approved":True,"h264":True,"cost_cents":0}
        self.assertEqual(choose_worker([worker,dict(worker,id="phone",benchmark_fps=5)],1080,1920,24),"pc")
        self.assertIsNone(choose_worker([dict(worker,cost_cents=1)],1080,1920,24))
        with self.assertRaises(ValueError):compile_job(dict(s,worlds=[]),REV)

    def test_persistence_and_stale_lease(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"jobs.sqlite"
            ledger=Ledger(path);job=ledger.submit(source(),REV)
            self.assertEqual(job,ledger.submit(source(),REV))
            old=ledger.claim(job,"first",ttl=30,now=100);ledger.close()
            ledger=Ledger(path)
            fresh=ledger.claim(job,"second",ttl=30,now=131)
            self.assertEqual(old["start"],fresh["start"])
            with self.assertRaises(ValueError):ledger.finish(old,"b"*64,now=132)
            ledger.finish(fresh,"b"*64,now=132)
            self.assertEqual(ledger.status(job)[0]["state"],"done")
            self.assertEqual(ledger.status(job)[0]["attempt"],2)
            ledger.close()

    @unittest.skipUnless(find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe"),"local tools optional")
    def test_render_resume_assemble_and_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);db=root/"jobs.sqlite";cache=root/"cache";cache.mkdir()
            ledger=Ledger(db);job=ledger.submit(source(),REV)
            run_one(ledger,job,"local",cache,REV);ledger.close()
            ledger=Ledger(db)
            self.assertEqual(ledger.status(job)[0]["state"],"done")
            run_one(ledger,job,"local",cache,REV)
            self.assertIsNone(run_one(ledger,job,"local",cache,REV))
            report=assemble(ledger,job,cache,root/"final.mp4",REV)
            self.assertEqual(report["frames"],30)
            self.assertEqual(report["segments"],2)
            row=ledger.status(job)[0]
            (cache/job/(str(row["start"])+"-"+row["sha256"]+".mp4")).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):assemble(ledger,job,cache,root/"bad.mp4",REV)
            self.assertEqual(ledger.status(job)[0]["state"],"queued")
            run_one(ledger,job,"local",cache,REV)
            recovered=assemble(ledger,job,cache,root/"recovered.mp4",REV)
            self.assertEqual(recovered["frames"],30)
            ledger.close()
