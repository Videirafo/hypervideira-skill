import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import gitmk_tree_reconcile as r


class TreeReconcileTests(unittest.TestCase):
    def fixture(self, directory):
        repo = Path(directory).resolve()/"fixture.git"
        subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
        blob=r.git(repo,"hash-object","-w","--stdin",data=b"synthetic skill").decode().strip()
        tree=r.git(repo,"mktree",data=f"100644 blob {blob}\tSKILL.md\n".encode()).decode().strip()
        raw=(f"tree {tree}\nauthor Example <example@users.noreply.github.com> 0 +0000\n"
             f"committer Example <example@users.noreply.github.com> 0 +0000\n\nFixture\n").encode()
        commit=r.git(repo,"hash-object","-t","commit","-w","--stdin",data=raw).decode().strip()
        return repo,commit,tree,blob

    def test_native_commit_and_tree_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            repo,commit,tree,blob=self.fixture(directory)
            entries,count=r.native_tree(repo,commit,tree)
            self.assertEqual(entries,{"SKILL.md":{"mode":"100644","type":"blob","sha":blob}})
            self.assertEqual(count,1)

    def test_wrong_tree_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            repo,commit,tree,blob=self.fixture(directory)
            with self.assertRaisesRegex(ValueError,"Commit tree differs"):
                r.native_tree(repo,commit,"a"*40)

    def test_tree_as_commit_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            repo,commit,tree,blob=self.fixture(directory)
            with self.assertRaisesRegex(ValueError,"not a commit"):
                r.native_tree(repo,tree,tree)

    def test_missing_tree_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            repo,commit,tree,blob=self.fixture(directory)
            with self.assertRaisesRegex(ValueError,"Missing or unexpected"):
                r.verify_trees(repo,["a"*40])

    def test_modified_object_rejected(self):
        data=b"real tree bytes"
        oid=hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest()
        r.check_object("tree",oid,data)
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            r.check_object("tree",oid,b"modified object")

    def test_incomplete_repository_mapping_rejected(self):
        root=Path(__file__).resolve().parents[1]/"references"
        catalog=json.loads((root/"gitmk-skills.json").read_text(encoding="utf-8"))
        companion=json.loads((root/"gitmk-companions-2026-12-27.json").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError,"repository mapping"):
            r.reconcile(catalog,companion,{})

    def test_wrong_native_catalog_blob_rejected(self):
        root=Path(__file__).resolve().parents[1]/"references"
        catalog=json.loads((root/"gitmk-skills.json").read_text(encoding="utf-8"))
        companion=json.loads((root/"gitmk-companions-2026-12-27.json").read_text(encoding="utf-8"))
        repos={x:"unused" for x in companion["tree_checks"]}
        first=sorted(repos)[0]
        entries={f"subtree{i}":{"type":"tree"} for i in range(companion["tree_checks"][first]["subtree_digests_verified"])}
        with patch.object(r,"native_tree",return_value=(entries,len(entries)+1)):
            with self.assertRaisesRegex(ValueError,"Catalog blob mismatch"):
                r.reconcile(catalog,companion,repos)

    def test_public_snapshot_matches_all_pins_and_is_not_activation(self):
        root=Path(__file__).resolve().parents[1]/"references"
        j=json.loads((root/"gitmk-tree-reconcile-2026-12-27.json").read_text(encoding="utf-8"))
        prior=json.loads((root/"gitmk-companions-2026-12-27.json").read_text(encoding="utf-8"))
        self.assertEqual(j["catalog_skills_verified"],365)
        self.assertEqual(j["companion_paths_reconciled"],3035)
        self.assertEqual(j["control_blobs_reconciled"],45)
        self.assertEqual(j["tree_positions_verified"],1572)
        self.assertEqual(j["tree_objects_verified"],1523)
        self.assertEqual({x["repo"] for x in j["repositories"]},set(prior["tree_checks"]))
        for x in j["repositories"]:
            self.assertEqual(x["commit"],prior["tree_checks"][x["repo"]]["expected"])
            self.assertEqual(x["tree"],prior["tree_checks"][x["repo"]]["reconstructed"])
            self.assertTrue(x["commit_object_verified"])
            self.assertEqual(x["local_blob_objects"],0)
        for key in ("companion_content_verified","dependency_closure_verified","file_rights_verified",
                    "runtime_verified","activation"):
            self.assertFalse(j[key])
