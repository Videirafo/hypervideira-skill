import tempfile
import unittest
from pathlib import Path
from scripts import agent_runtime as r

REV = "a"*40
OTHER = "b"*40

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"runtime.sqlite3"
        r.init(self.db)
    def submit(self, project="demo", revision=REV, cap="route", arg="mobile game"):
        return r.enqueue(self.db,project,revision,cap,arg)["job_id"]
    def test_idempotent(self):
        self.assertEqual(self.submit(),self.submit())
        self.assertEqual(len(r.status(self.db,"demo",REV)["jobs"]),1)
    def test_actual_route(self):
        key=self.submit()
        result=r.run_one(self.db,"demo",REV,"worker")
        self.assertEqual(result["state"],"done")
        self.assertIn("games",result["receipt"]["payload"]["result"]["modules"])
        self.assertEqual(r.evidence(self.db,"demo",REV,key)["receipt"],result["receipt"])
    def test_project_and_revision_isolation(self):
        self.submit()
        self.assertEqual(r.run_one(self.db,"other",REV,"worker")["state"],"idle")
        self.assertEqual(r.run_one(self.db,"demo",OTHER,"worker")["state"],"idle")
    def test_claim_recovery(self):
        self.submit()
        first=r.claim(self.db,"demo",REV,"one",lambda:100)
        self.assertIsNone(r.claim(self.db,"demo",REV,"two",lambda:101))
        second=r.claim(self.db,"demo",REV,"two",lambda:161)
        self.assertEqual(second["attempt"],2)
        with self.assertRaises(ValueError):
            r.complete(self.db,first,{},clock=lambda:162)
        self.assertEqual(r.complete(self.db,second,{},clock=lambda:162)["state"],"done")
    def test_bounded_retry(self):
        self.submit()
        for n in range(3):
            job=r.claim(self.db,"demo",REV,"worker",lambda:100)
            result=r.complete(self.db,job,{},ok=False,clock=lambda:101)
        self.assertEqual(result["state"],"failed")
        self.assertIsNone(r.claim(self.db,"demo",REV,"worker",lambda:102))
    def test_expired_last_attempt(self):
        self.submit()
        for n in range(3):
            self.assertIsNotNone(r.claim(self.db,"demo",REV,"worker",lambda:100+61*n))
        self.assertIsNone(r.claim(self.db,"demo",REV,"worker",lambda:283))
        self.assertEqual(r.status(self.db,"demo",REV)["jobs"][0]["state"],"failed")
    def test_cancel(self):
        key=self.submit()
        job=r.claim(self.db,"demo",REV,"worker",lambda:100)
        self.assertTrue(r.cancel(self.db,"demo",REV,key)["cancelled"])
        with self.assertRaises(ValueError): r.complete(self.db,job,{},clock=lambda:101)
    def test_unlisted_capability(self):
        with self.assertRaises(ValueError): self.submit(cap="shell")
    def test_invalid_revision(self):
        with self.assertRaises(ValueError): self.submit(revision="latest")
    def test_learning_pending(self):
        key=self.submit()
        r.run_one(self.db,"demo",REV,"worker")
        lesson=r.learning_candidate(self.db,"demo",REV,key)
        self.assertEqual(lesson["status"],"pending_review")
        self.assertFalse(lesson["automatically_promoted"])
    def test_no_cross_scope_receipt(self):
        key=self.submit()
        r.run_one(self.db,"demo",REV,"worker")
        with self.assertRaises(ValueError): r.evidence(self.db,"other",REV,key)
    def test_receipt_tampering(self):
        key=self.submit()
        r.run_one(self.db,"demo",REV,"worker")
        with r.connection(self.db) as db:
            db.execute("UPDATE jobs SET receipt=replace(receipt,'local_builtin','changed') WHERE id=?",(key,))
        with self.assertRaises(ValueError): r.evidence(self.db,"demo",REV,key)
    def test_catalog(self):
        self.submit(cap="catalog-search",arg="mobile")
        result=r.run_one(self.db,"demo",REV,"worker")
        self.assertIn("mobile",result["receipt"]["payload"]["result"]["matches"])
    def test_no_private_path(self):
        with self.assertRaises(ValueError): r.enqueue(self.db,"demo",REV,"repository-check","other")
    def test_portable_selector(self):
        self.submit(cap="skill-select",arg="teste de isolamento multi tenant")
        result=r.run_one(self.db,"demo",REV,"worker")
        self.assertEqual(result["receipt"]["payload"]["result"]["skills"][0]["name"],"tenant-isolation-testing")
    def test_concurrent_workers(self):
        from concurrent.futures import ThreadPoolExecutor
        self.submit()
        with ThreadPoolExecutor(max_workers=2) as pool:
            claims=list(pool.map(lambda worker:r.claim(self.db,"demo",REV,worker),("worker1","worker2")))
        self.assertEqual(sum(item is not None for item in claims),1)
    def test_reviewed_learning_round_trip(self):
        from scripts import intelligence, learning
        key=self.submit(cap="skill-select",arg="game economy")
        r.run_one(self.db,"demo",REV,"worker")
        lesson=r.learning_candidate(self.db,"demo",REV,key)
        db=Path(self.tmp.name)/"memory.sqlite3"
        intelligence.init_db(db)
        note=intelligence.add(db,"demo",lesson["kind"],lesson["title"],lesson["body"])
        with self.assertRaises(ValueError): learning.recall(db,"demo",note)
        learning.review(db,"demo",note,"approved","Synthetic fixture reviewed against local receipt.")
        self.assertEqual(learning.recall(db,"demo",note)["status"],"approved")
        with self.assertRaises(ValueError): learning.recall(db,"other",note)
    def test_repository_check(self):
        self.submit(cap="repository-check",arg="public")
        result=r.run_one(self.db,"demo",REV,"worker")
        self.assertTrue(result["receipt"]["payload"]["result"]["passed"])

    def test_valid_receipt_for_other_job_is_refused(self):
        first = self.submit()
        r.run_one(self.db, "demo", REV, "worker")
        second = self.submit(arg="agent evaluation")
        r.run_one(self.db, "demo", REV, "worker")
        with r.connection(self.db) as db:
            db.execute("UPDATE jobs SET receipt=(SELECT receipt FROM jobs WHERE id=?) WHERE id=?",
                       (first, second))
        with self.assertRaises(ValueError):
            r.learning_candidate(self.db, "demo", REV, second)

    def test_reclaim_drops_stale_failure(self):
        key = self.submit()
        job = r.claim(self.db, "demo", REV, "one")
        r.complete(self.db, job, {}, ok=False)
        self.assertEqual(r.evidence(self.db, "demo", REV, key)["state"], "queued")
        second = r.claim(self.db, "demo", REV, "two")
        with self.assertRaises(ValueError):
            r.evidence(self.db, "demo", REV, key)
        r.complete(self.db, second, {}, ok=False)
        r.cancel(self.db, "demo", REV, key)
        with self.assertRaises(ValueError):
            r.learning_candidate(self.db, "demo", REV, key)

    def test_reject_inconsistent_completion(self):
        self.submit()
        job = r.claim(self.db, "demo", REV, "worker")
        for field, bad in (("worker", "other"), ("capability", "skill-select"),
                           ("argument", "different"), ("attempt", True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                r.complete(self.db, {**job, field: bad}, {})
        with self.assertRaises(ValueError):
            r.complete(self.db, job, {}, ok="false")
        self.assertEqual(r.complete(self.db, job, {})["state"], "done")

    def test_receipt_state_and_input_are_bound(self):
        key = self.submit()
        r.run_one(self.db, "demo", REV, "worker")
        for field, value in (("state", "failed"), ("attempts", 2), ("worker", "other"),
                             ("argument", "different")):
            with self.subTest(field=field):
                with r.connection(self.db) as db:
                    previous = db.execute(f"SELECT {field} FROM jobs").fetchone()[0]
                    db.execute(f"UPDATE jobs SET {field}=?", (value,))
                with self.assertRaises(ValueError):
                    r.evidence(self.db, "demo", REV, key)
                with r.connection(self.db) as db:
                    db.execute(f"UPDATE jobs SET {field}=?", (previous,))

    def test_duplicate_receipt_keys_rejected(self):
        key = self.submit()
        r.run_one(self.db, "demo", REV, "worker")
        with r.connection(self.db) as db:
            raw = db.execute("SELECT receipt FROM jobs").fetchone()[0]
            db.execute("UPDATE jobs SET receipt=?", ('{"sha256":"invalid",' + raw[1:],))
        with self.assertRaises(ValueError):
            r.evidence(self.db, "demo", REV, key)

    def test_untrusted_proposal_cannot_change_host_request(self):
        base = (self.db, "demo", REV, "route", "mobile game")
        for raw in ('{"action":"publish"}', '{"action":"skill-select"}',
                    '{"action":"send","action":"route"}', '{"action":"route","argument":"other"}',
                    '{"action":"route","approval":true}', 'route', '[]', '{"action":["route"]}',
                    ' ' * 257 + '{"action":"route"}', '{"action":"route"}{}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                r.propose(*base, raw)
        self.assertEqual(r.status(self.db, "demo", REV)["jobs"], [])
        allowed = r.propose(*base, '{"action":"route"}')
        self.assertEqual(allowed, r.enqueue(*base))
        self.assertFalse(allowed["external_actions"])

    def test_proposal_cannot_grant_an_unknown_capability(self):
        with self.assertRaises(ValueError):
            r.propose(self.db, "demo", REV, "send", "message", '{"action":"send"}')

    def test_modified_input_rejected_before_dispatch(self):
        from unittest.mock import patch
        self.submit()
        with r.connection(self.db) as db:
            db.execute("UPDATE jobs SET argument='changed'")
        with patch.object(r, "dispatch") as call:
            with self.assertRaises(ValueError):
                r.run_one(self.db, "demo", REV, "worker")
            call.assert_not_called()

    def test_cli_propose_reads_stdin_only_as_action(self):
        import contextlib
        import io
        from unittest.mock import patch
        args = ["--db", str(self.db), "propose", "--project", "demo", "--revision", REV,
                "--capability", "route", "--argument", "mobile game"]
        with patch("sys.stdin", io.StringIO('{"action":"route"}')), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(r.main(args), 0)
        with patch("sys.stdin", io.StringIO('{"action":"send"}')), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as failure:
                r.main(args)
            self.assertEqual(failure.exception.code, 2)
        self.assertEqual(len(r.status(self.db, "demo", REV)["jobs"]), 1)
