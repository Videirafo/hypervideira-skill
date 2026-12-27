import hashlib
import tempfile
import sys
from unittest.mock import patch
import json
from pathlib import Path
import unittest
from scripts import gitmk_tier1 as t

class GitMKTier1Tests(unittest.TestCase):
    def fixture(self):
        row={"repo":"example/skills","tree":"a"*40,"path":"skills/demo/SKILL.md","blob":"b"*40,
             "bytes":21,"id":"demo","name_collision":False,"existing_name":False}
        catalog={"source":"source","snapshot_date":"date","skills":[row]}
        obs={"repo":row["repo"],"path":row["path"],"blob":row["blob"],"integrity_verified":True,
             "sha256":"c"*64,"signals":[]}
        license={"repo":row["repo"],"tree":row["tree"],"path":"LICENSE","blob":"d"*40,"sha256":"e"*64,
                 "root_text_matched":True}
        batch={"catalog_source":"source","catalog_snapshot":"date","records":[obs],"licenses":[license]}
        tree={"sha":row["tree"],"truncated":False,"tree":[{"path":row["path"],"sha":row["blob"],
              "type":"blob","mode":"100644","size":21},{"path":"LICENSE","sha":license["blob"],"type":"blob","mode":"100644"}]}
        return catalog,[batch],{row["repo"]:tree}

    def test_pilot_requires_complete_tree(self):
        c,b,trees=self.fixture()
        self.assertEqual(t.plan(c,b,trees)[0]["reasons"],[])
        trees["example/skills"]["truncated"]=True
        with self.assertRaises(ValueError): t.plan(c,b,trees)

    def test_companions_and_nested_license_block(self):
        c,b,trees=self.fixture()
        entries=trees["example/skills"]["tree"]
        entries.append({"path":"skills/demo/helper.py","type":"blob","mode":"100644","sha":"f"*40})
        entries.append({"path":"skills/LICENSE.md","type":"blob","mode":"100644","sha":"f"*40})
        reasons=t.plan(c,b,trees)[0]["reasons"]
        self.assertEqual(reasons,["companion-files","nested-license-review"])

    def test_unverified_observation_rejected(self):
        c,b,trees=self.fixture()
        b[0]["records"][0]["integrity_verified"]=False
        with self.assertRaises(ValueError): t.plan(c,b,trees)

    def test_root_license_mismatch_blocked(self):
        c,b,trees=self.fixture()
        b[0]["licenses"][0]["blob"]="0"*40
        self.assertIn("missing-root-license",t.plan(c,b,trees)[0]["reasons"])

    def package_fixture(self, directory):
        packages=Path(directory)/"input"
        folder=packages/"demo"
        folder.mkdir(parents=True)
        skill=b"---\nname: demo\n---\n"
        license=b"Example license"
        (folder/"SKILL.md").write_bytes(skill)
        (folder/"LICENSE").write_bytes(license)
        rows=[{"id":"demo","blob":t.git_blob(skill),"sha256":hashlib.sha256(skill).hexdigest(),
               "root_license_sha256":hashlib.sha256(license).hexdigest(),"reasons":[]}]
        return rows,packages

    def test_existing_output_cannot_reuse_stale_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            # Windows runners may return DOS short names for the temp directory.
            directory=Path(directory).resolve(strict=True)
            rows,packages=self.package_fixture(directory)
            output=Path(directory)/"run"
            (output/"reports").mkdir(parents=True)
            with patch.object(t.shutil,"which",return_value=sys.executable), patch.object(t.subprocess,"run") as scan:
                with self.assertRaises(FileExistsError):
                    t.run(rows,packages,output)
                scan.assert_not_called()

    def test_changed_staged_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            # Windows runners may return DOS short names for the temp directory.
            directory=Path(directory).resolve(strict=True)
            rows,packages=self.package_fixture(directory)
            output=Path(directory)/"run"
            def scan(*args,**kwargs):
                (output/"packages/demo/SKILL.md").write_bytes(b"changed")
                return t.subprocess.CompletedProcess(args[0],0)
            with patch.object(t.shutil,"which",return_value=sys.executable), patch.object(t.subprocess,"run",side_effect=scan):
                with self.assertRaisesRegex(ValueError,"Package changed"):
                    t.run(rows,packages,output)
            self.assertNotEqual((packages/"demo/SKILL.md").read_bytes(),b"changed")

    def test_manifest_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            # Windows runners may return DOS short names for the temp directory.
            directory=Path(directory).resolve(strict=True)
            rows,packages=self.package_fixture(directory)
            output=Path(directory)/"run"
            def scan(*args,**kwargs):
                (output/"package-manifest.json").write_text("{}")
                return t.subprocess.CompletedProcess(args[0],0)
            with patch.object(t.shutil,"which",return_value=sys.executable), patch.object(t.subprocess,"run",side_effect=scan):
                with self.assertRaisesRegex(ValueError,"manifest changed"):
                    t.run(rows,packages,output)

    def test_unexpected_staged_package_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            # Windows runners may return DOS short names for the temp directory.
            directory=Path(directory).resolve(strict=True)
            rows,packages=self.package_fixture(directory)
            (packages/"unexpected").mkdir()
            with patch.object(t.shutil,"which",return_value=sys.executable), patch.object(t.subprocess,"run") as scan:
                with self.assertRaisesRegex(ValueError,"Unexpected package set"):
                    t.run(rows,packages,Path(directory)/"run")
                scan.assert_not_called()

    def test_fresh_run_uses_actual_exit_and_private_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            # Windows runners may return DOS short names for the temp directory.
            directory=Path(directory).resolve(strict=True)
            rows,packages=self.package_fixture(directory)
            output=Path(directory)/"run"
            def scan(command, **kwargs):
                self.assertEqual(command[2],str(output/"packages"))
                self.assertIn("--no-llm",command)
                self.assertEqual(list((output/"reports").iterdir()),[])
                self.assertEqual(set(kwargs["env"]),{"PATH","HOME","LANG"})
                self.assertTrue((output/"package-manifest.json").is_file())
                return t.subprocess.CompletedProcess(command,1)
            with patch.object(t.shutil,"which",return_value=sys.executable), patch.object(t.subprocess,"run",side_effect=scan), patch.object(t,"_collect",return_value={"static_pass":0}) as collect:
                self.assertEqual(t.run(rows,packages,output),{"static_pass":0})
                self.assertEqual(collect.call_args.args[3],1)
                self.assertEqual(collect.call_args.args[1],output/"packages")

    def test_output_inside_checkout_or_packages_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory).resolve(strict=True)
            rows,packages=self.package_fixture(directory)
            checkout=directory/"checkout"
            checkout.mkdir()
            with patch.object(t,"ROOT",checkout), patch.object(t.subprocess,"run") as scan:
                for output in (checkout/"run",packages/"run"):
                    with self.subTest(output=output):
                        with self.assertRaisesRegex(ValueError,"outside the checkout and packages"):
                            t.run(rows,packages,output)
                        self.assertFalse(output.exists())
                scan.assert_not_called()

    def test_real_public_summary(self):
        root=Path(__file__).resolve().parents[1]
        data=json.loads((root/"references/gitmk-tier1-2026-12-27.json").read_text(encoding="utf-8"))
        catalog=json.loads((root/"references/gitmk-skills.json").read_text(encoding="utf-8"))
        known={(r["repo"],r["path"]):r["blob"] for r in catalog["skills"]}
        self.assertEqual(data["catalog_total"],365)
        self.assertEqual(data["evaluated"],12)
        self.assertRegex(data["run_manifest_sha256"],r"^[0-9a-f]{64}$")
        self.assertEqual(data["static_pass"],12)
        self.assertEqual(data["not_evaluated"],353)
        self.assertFalse(data["activation"])
        for row in data["results"]:
            self.assertEqual(known[(row["repo"],row["path"])],row["blob"])
            self.assertTrue(row["static_pass"])
            self.assertFalse(row["runtime_pass"])
            self.assertFalse(row["file_rights_verified"])
            self.assertEqual(row["incomplete_scans"],[])
