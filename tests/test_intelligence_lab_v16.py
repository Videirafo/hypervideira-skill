import json
import shutil
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from scripts.intelligence_lab_v16 import Knowledge, alignment, character, extract, render, route, sha, textgrid, probe_media, handoff, execute_handoff

class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.audio=self.p/"voice.wav"
        with wave.open(str(self.audio),"wb") as f:
            f.setparams((1,2,16000,0,"NONE","not compressed"));f.writeframes(b"\0\0"*16000)
        self.profile={"id":"original-demo","palette":{"cloth":"#2266aa"}}
        self.phones={"schema":"videira.phone-alignment/1","audio_sha256":sha(self.audio),"method":"synthetic_fixture","phones":[{"start":0,"end":.2,"phone":"m"},{"start":.2,"end":.6,"phone":"a"},{"start":.6,"end":1,"phone":"o"}]}
    def test_ingest_memory_isolation(self):
        d=self.p/"notes.md";d.write_text("voz neural em português",encoding="utf-8")
        with Knowledge(self.p/"db.sqlite") as k:
            a=k.ingest("a",d);self.assertEqual(a,k.ingest("a",d));self.assertEqual(len(k.search("a","voz")["hits"]),1);self.assertFalse(k.search("b","voz")["hits"])
            mid=k.remember("a","voice","decision","testar Dora")
            self.assertFalse(k.plan("a","voice","voz")["reviewed_memory"])
            with self.assertRaises(ValueError):k.review("b",mid,"memory")
            k.review("a",mid,"memory")
        with Knowledge(self.p/"db.sqlite") as k:
            self.assertEqual(k.plan("a","voice","voz")["reviewed_memory"][0]["id"],mid)
            self.assertFalse(k.plan("a","qa","voz")["reviewed_memory"])
    def test_docx(self):
        f=self.p/"sample.docx"
        with zipfile.ZipFile(f,"w") as z:z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Roteiro</w:t></w:r></w:p></w:body></w:document>')
        self.assertEqual(extract(f)[0][0]["text"],"Roteiro")
    def test_pdf_text(self):
        if not shutil.which("pdftotext"):self.skipTest("pdftotext absent")
        # Minimal original textual fixture, not a scanned PDF.
        f=self.p/"sample.pdf"
        stream=b"BT /F1 12 Tf 40 100 Td (Roteiro de teste) Tj ET"
        objs=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"\nendstream"]
        buf=bytearray(b"%PDF-1.4\n"); offsets=[]
        for i,obj in enumerate(objs,1):
            offsets.append(len(buf));buf.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
        start=len(buf);buf.extend(b"xref\n0 6\n0000000000 65535 f \n")
        for n in offsets:buf.extend(f"{n:010d} 00000 n \n".encode())
        buf.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode());f.write_bytes(buf)
        rows,method=extract(f);self.assertEqual(method,"pdf_first_100_pages");self.assertIn("Roteiro de teste",rows[0]["text"])
        self.assertEqual(rows[0]["page"],1)
    def test_media_subtitle(self):
        if not shutil.which("ffprobe"):self.skipTest("ffprobe absent")
        s=self.p/"captions.srt";s.write_text("1\n00:00:00,000 --> 00:00:00,800\nTeste\n",encoding="utf-8")
        rows,method=extract(self.audio,s);self.assertEqual(method,"media_supplied_subtitles");self.assertEqual(rows[0]["text"],"Teste")
        with Knowledge(self.p/"db.sqlite") as k:
            k.ingest("test",self.audio,s);self.assertEqual(k.search("test","teste")["hits"][0]["location"]["sidecar_sha256"],sha(s))
    def test_character(self):
        g=character(self.profile);self.assertEqual(g["asset"]["version"],"2.0");self.assertEqual(len(g["animations"]),3)
        self.assertEqual(g["extras"]["identity_sha256"],character(self.profile)["extras"]["identity_sha256"])
        self.assertNotEqual(g["extras"]["identity_sha256"],character({"id":"another"})["extras"]["identity_sha256"])
        with self.assertRaises(ValueError):character({"id":"../bad"})
    def test_textgrid(self):
        t=self.p/"phones.TextGrid";t.write_text('item [1]:\n    class = "IntervalTier"\n    name = "phones"\n    intervals [1]:\n        xmin = 0\n        xmax = 0.5\n        text = "m"\n    intervals [2]:\n        xmin = 0.5\n        xmax = 1\n        text = "a"\n',encoding="utf-8")
        x=alignment(textgrid(t,self.audio),self.audio);self.assertEqual(x["visemes"],[{"start":0,"end":15,"value":"M"},{"start":15,"end":30,"value":"A"}])
    def test_alignment_invalid(self):
        x=alignment(self.phones,self.audio)
        self.assertEqual(x["frames"],30);self.assertEqual([i["value"] for i in x["visemes"]],["M","A","O"])
        with self.assertRaises(ValueError):alignment(dict(self.phones,audio_sha256="bad"),self.audio)
        with self.assertRaises(ValueError):alignment(dict(self.phones,phones=[{"start":.5,"end":.2,"phone":"a"}]),self.audio)
    def test_render(self):
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):self.skipTest("FFmpeg absent")
        try:import PIL
        except ImportError:self.skipTest("Pillow absent")
        out=self.p/"preview.mp4";q=render(self.audio,alignment(self.phones,self.audio),self.profile,out)
        self.assertEqual(q["decode"],"PASS");self.assertEqual({s["codec_type"] for s in q["metadata"]["streams"]},{"video","audio"})
        rows=self.p/"video.srt";rows.write_text("1\n00:00:00,000 --> 00:00:00,700\nCena de teste\n",encoding="utf-8");self.assertEqual(extract(out,rows)[0][0]["text"],"Cena de teste")
        with self.assertRaises(ValueError):render(self.audio,alignment(self.phones,self.audio),self.profile,out)
    def test_handoff(self):
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):self.skipTest("FFmpeg absent")
        try:import PIL
        except ImportError:self.skipTest("Pillow absent")
        archive=self.p/"job.zip";out=self.p/"transfer.mp4"
        q=handoff(self.audio,alignment(self.phones,self.audio),self.profile,archive)
        self.assertFalse(q["dispatch"])
        with self.assertRaises(ValueError):execute_handoff(archive,out)
        r=execute_handoff(archive,out,True)
        self.assertEqual(r["package_sha256"],sha(archive));self.assertEqual(r["result"]["decode"],"PASS")
        broken=self.p/"broken.zip"
        with zipfile.ZipFile(archive) as a,zipfile.ZipFile(broken,"w") as b:
            for n in a.namelist():b.writestr(n,b"corrupted" if n=="voice.wav" else a.read(n))
        with self.assertRaises(ValueError):execute_handoff(broken,self.p/"bad.mp4",True)
    def test_route(self):
        worker={"id":"gpu","kind":"kaggle","approved":True,"online":True,"terminal_ready":True,"official_auth":True,"h264":True,"cost_cents":0,"free_bytes":2**32,"ram_bytes":2**32,"benchmark_fps":60}
        local=dict(worker,id="pc",kind="pc",benchmark_fps=20)
        job={"purpose":"personal_research","data_class":"synthetic","width":360,"height":640,"segment_frames":30}
        self.assertEqual(route(job,[worker,local])["selected"],"gpu")
        self.assertEqual(route(dict(job,purpose="local_production"),[worker,local])["selected"],"pc")
        self.assertIsNone(route(dict(job,data_class="private"),[worker])["selected"])
        self.assertFalse(route(job,[worker])["dispatch"])
        self.assertIsNone(route(job,[dict(worker,official_auth=False)])["selected"])
if __name__=="__main__":unittest.main()
