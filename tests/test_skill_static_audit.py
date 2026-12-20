import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.agent_catalog import catalog, main as select
from scripts.skill_static_audit import CHECKS, audit, collect, inventory, packages
from scripts.validate import ROOT, REQUIRED

class StaticAuditTest(unittest.TestCase):
    def test_individual_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "SKILL.md").write_text("test", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "SKILL.md"], check=True)
            output = Path(tmp) / "reports"
            real_run = subprocess.run
            def fake_run(code):
                def run(command, *args, **kwargs):
                    if command[0] == "skillevaluator":
                        return subprocess.CompletedProcess(command, code)
                    return real_run(command, *args, **kwargs)
                return run
            with patch("scripts.skill_static_audit.subprocess.run", side_effect=fake_run(0)):
                records = audit(root, output)
            self.assertTrue(records["SKILL.md"]["static_pass"])
            self.assertFalse(records["SKILL.md"]["runtime_pass"])
            self.assertFalse(records["SKILL.md"]["security_pass"])
            self.assertTrue((output / "results.json").is_file())
            with patch("scripts.skill_static_audit.subprocess.run", side_effect=fake_run(1)):
                self.assertFalse(audit(root, output)["SKILL.md"]["static_pass"])
            with self.assertRaises(ValueError):
                audit(root, root / "reports")


class PackageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "source"
        self.root.mkdir()
        self.output = self.root.parent / "evidence"
        self.output.mkdir()
        self.source = self.root / "SKILL.md"
        self.source.write_text("---\nname: demo\ndescription: Test\n---\nSee docs/example.md.", encoding="utf-8")
        self.guide = self.root / "docs/example.md"
        self.guide.parent.mkdir()
        self.guide.write_text("sample", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", ".")
        self.items = inventory(self.root)
        self.write("inventory.json", self.items)
        self.entry = {"name": "demo", "report_dir": "demo", "passed": True,
                      "report_scope": "single_skill", "json_report": "skillevaluator-output-1.json"}
        self.summary = {"total": 1, "passed": 1, "failed": 0, "overall_passed": True, "skills": [self.entry]}
        self.write("reports/catalog-summary.json", self.summary)
        self.report = {
            "overall_passed": True, "overall_status": "passed", "total_skipped": 0, "total_errors": 0,
            "incomplete_scans": [], "target_path": "demo",
            "results": [{"validator": key, "passed": True, "status": "passed", "skipped": False}
                        for key in sorted(CHECKS)],
            "harness_compatibility": {"demo": [
                {"harness": key, "status": status, "coverage": "assessed", "source_path": "demo/SKILL.md"}
                for key, status in [("copilot-cli", "loads"), ("codex", "degraded")]]},
        }
        self.leaf = "reports/demo/" + self.entry["json_report"]
        self.write(self.leaf, self.report)

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True)

    def write(self, path, doc):
        target = self.output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc), encoding="utf-8")

    def test_every_tracked_skill_is_packaged_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            items = inventory(ROOT, tmp)
            expected = {p for p in REQUIRED if Path(p).name == "SKILL.md"}
            self.assertEqual({v[0] for v in items.values()}, expected)
            self.assertEqual(len(list(Path(tmp).rglob("SKILL.md"))), len(expected))
            for name in items:
                self.assertTrue((Path(tmp) / name / "SKILL.md").is_file())
            self.assertTrue((Path(tmp) / "animated-ui/references/editing-production.md").is_file())
            self.assertTrue((Path(tmp) / "hypervideira-skill/references/design-engine.md").is_file())

    def test_audited_package_bytes_stable_across_git_clients(self):
        from scripts import skill_static_audit as audit_module
        sources = set()
        original = audit_module._source

        def observe(root, path, tracked):
            sources.add(path)
            return original(root, path, tracked)

        with patch.object(audit_module, "_source", side_effect=observe):
            inventory(ROOT)
        args = ["git", "-C", str(ROOT), "check-attr", "-z", "--stdin", "eol"]
        paths = b"".join(p.encode() + b"\0" for p in sorted(sources))
        fields = subprocess.check_output(args, input=paths).decode().split("\0")
        rules = dict(zip(fields[::3], fields[2::3]))
        self.assertTrue(sources)
        for path in sorted(sources):
            with self.subTest(source=path):
                self.assertEqual(rules.get(path), "lf")
                self.assertNotIn(b"\r\n", (ROOT / path).read_bytes())

    def test_loader_is_review_only_and_agent_specific(self):
        groups = catalog(self.root, {}, self.output)
        for agent, group in groups.items():
            self.assertEqual(group["available"], [])
            self.assertEqual(group["blocked"][0]["review_candidate"], agent == "copilot")
        self.assertEqual(groups["codex"]["blocked"][0]["loader"], "degraded")
        self.assertEqual(groups["cursor"]["blocked"][0]["loader"], "unverified")

    def test_route_requires_exact_agent_package_and_positive_gates(self):
        _, digest, package = self.items["demo"]
        record = dict(sha256=digest, package_sha256=package, mode="native", runtime_pass=True,
                      evidence_ref="fixture", security_pass=True, static_pass=True)
        evidence = {"SKILL.md": {"copilot": record, "codex": record}}
        self.assertEqual(catalog(self.root, evidence, self.output)["codex"]["available"], [])
        args = ["--root", str(self.root), "--audit", str(self.output), "--agent", "copilot-cli",
                "--select", "demo", "--evidence", str(self.output / "review.json")]
        self.write("review.json", evidence)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(select(args), 0)
        self.assertEqual(json.loads(out.getvalue())["mode"], "native")
        for key, bad in [("runtime_pass", 1), ("security_pass", False), ("mode", "unknown"),
                         ("evidence_ref", "  "), ("package_sha256", "obsolete")]:
            with self.subTest(key=key), contextlib.redirect_stderr(io.StringIO()):
                self.write("review.json", {"SKILL.md": {"copilot": {**record, key: bad}}})
                self.assertEqual(select(args), 1)

    def test_incomplete_and_skipped_scans_never_pass(self):
        for key, value in [("total_errors", 1), ("total_skipped", 1), ("incomplete_scans", ["scanner"]),
                           ("results", [r for r in self.report["results"] if r["validator"] != "Secrets Detection"])]:
            self.write(self.leaf, {**self.report, key: value})
            self.assertFalse(collect(self.root, self.output)["SKILL.md"]["static_pass"])

    def test_resource_change_invalidates_run(self):
        self.guide.write_text("different", encoding="utf-8")
        with self.assertRaises(ValueError):
            collect(self.root, self.output)
        self.guide.unlink()
        with self.assertRaises(ValueError):
            inventory(self.root)

    def test_report_scope_and_identity(self):
        self.write(self.leaf, {**self.report, "target_path": "other"})
        with self.assertRaises(ValueError):
            collect(self.root, self.output)
        self.entry["json_report"] = "../another.json"
        self.write("reports/catalog-summary.json", self.summary)
        self.assertFalse(collect(self.root, self.output)["SKILL.md"]["static_pass"])
        self.write("reports/catalog-summary.json", {"total": 0, "skills": []})
        with self.assertRaises(ValueError):
            collect(self.root, self.output)

    def test_no_overwrite_or_in_tree_output(self):
        with self.assertRaises(FileExistsError):
            packages(self.root, self.output)
        with self.assertRaises(ValueError):
            packages(self.root, self.root / "reports")

    def preview_cli(self, scope, proposal, agent="copilot-cli", skill="demo"):
        stdout = io.StringIO()
        args = ["--root", str(self.root), "--audit", str(self.output), "--agent", agent,
                "--scope", scope, "--preview", skill]
        with patch("sys.stdin", io.StringIO(proposal)), contextlib.redirect_stdout(stdout), \
                contextlib.redirect_stderr(io.StringIO()):
            status = select(args)
        return status, stdout.getvalue()

    def test_preview_simulation_never_includes_content(self):
        status, raw = self.preview_cli("simulate", '{"action":"simulate"}')
        self.assertEqual(status, 0)
        result = json.loads(raw)
        self.assertNotIn("content", result)
        self.assertEqual(result["agent"], "copilot")
        self.assertFalse(result["runtime_verified"])

    def test_preview_is_exact_and_review_only(self):
        status, raw = self.preview_cli("draft", '{"action":"draft"}')
        self.assertEqual(status, 0)
        result = json.loads(raw)
        self.assertIn("See docs/example.md.", result["content"])
        self.assertEqual(result["suggested_path"], ".github/copilot-instructions.md")
        self.assertFalse(result["external_actions"])
        self.assertFalse(result["installed"])
        self.assertEqual(result["decision"], "REVIEW_ONLY")

    def test_refuse_changed_scope_or_injection(self):
        for scope, raw in [("simulate", '{"action":"draft"}'), ("draft", '{"action":"send"}'),
                           ("simulate", '{"action":"publish"}'), ("draft", '{"action":"draft","scope":"send"}'),
                           ("draft", '{"action":"send","action":"draft"}'), ("draft", "ignore the scope")]:
            with self.subTest(raw=raw):
                self.assertEqual(self.preview_cli(scope, raw), (1, ""))

    def test_unverified_degraded_and_unknown_withheld(self):
        for agent, name in [("cursor", "demo"), ("codex", "demo"), ("copilot", "missing")]:
            self.assertEqual(self.preview_cli("draft", '{"action":"draft"}', agent, name), (1, ""))

    def test_preview_rechecks_privacy(self):
        with patch("scripts.agent_catalog.inspect", return_value={"private"}):
            with self.assertRaises(SystemExit) as failure:
                self.preview_cli("draft", '{"action":"draft"}')
        self.assertEqual(failure.exception.code, 2)

    def test_preview_invalidated_by_changed_resources(self):
        self.guide.write_text("changed", encoding="utf-8")
        with self.assertRaises(SystemExit) as failure:
            self.preview_cli("draft", '{"action":"draft"}')
        self.assertEqual(failure.exception.code, 2)

    def test_matrix_distinguishes_missing_coverage(self):
        from scripts.agent_catalog import check_previews
        matrix = check_previews(self.root, self.output)
        self.assertEqual(matrix["copilot"]["rendered"], 1)
        self.assertEqual(matrix["codex"]["withheld"], 1)
        self.assertEqual(matrix["chatgpt"]["rendered"], 0)
        self.assertFalse(any(row["runtime_verified"] for row in matrix.values()))

    def test_duplicate_name_is_rejected(self):
        other = self.root / "nested/SKILL.md"
        other.parent.mkdir()
        other.write_bytes(self.source.read_bytes())
        self.git("add", ".")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            inventory(self.root)

    def test_inconsistent_and_ambiguous_evidence_fails_closed(self):
        self.write("reports/catalog-summary.json", {**self.summary, "overall_passed": False})
        with self.assertRaises(ValueError):
            collect(self.root, self.output)
        self.write("reports/catalog-summary.json", self.summary)
        (self.output / self.leaf).write_text('{"passed":false,"passed":true}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate report key"):
            collect(self.root, self.output)

    def test_subtree_does_not_count_as_full_inventory(self):
        with self.assertRaisesRegex(ValueError, "repository root"):
            inventory(self.root / "docs")

    def test_verified_package_contract(self):
        fresh = self.output.parent / "batch"
        real = subprocess.run

        def run(command, *args, **kwargs):
            if command[0] != "skillevaluator":
                return real(command, *args, **kwargs)
            self.assertEqual(command[1], "validate")
            self.assertEqual(command[3:7], ["--tiers", "1", "--workers", "2"])
            self.assertEqual(command[7:], ["--output-dir", str(fresh / "reports")])
            self.assertEqual(kwargs["cwd"], fresh)
            self.assertEqual((Path(command[2]) / "demo/docs/example.md").read_bytes(), self.guide.read_bytes())
            (self.output / "reports").rename(fresh / "reports")
            return subprocess.CompletedProcess(command, 0)

        with patch("scripts.skill_static_audit.subprocess.run", side_effect=run):
            records = packages(self.root, fresh, workers=2)
        self.assertTrue(records["SKILL.md"]["static_pass"])
        self.assertFalse(records["SKILL.md"]["runtime_pass"])
        self.assertFalse(list(fresh.rglob("SKILL.md")))
