import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import team_workflow as t, intelligence, agent_runtime as r

REV = "a" * 40

def snapshot(project="demo", **overrides):
    return {"schema":1, "project":project, "revision":REV, "objective":"Synthetic task",
            "decisions":["Reviewed plan"], "completed":[], "pending":["Check results"],
            "constraints":["No external actions"], "next_action":"Review outputs", **overrides}

class TeamTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db=Path(temp.name)/"memory.sqlite3"
        intelligence.init_db(self.db)
        self.queue=Path(temp.name)/"queue.sqlite3"
        r.init(self.queue)

    def test_save_resume_exact_scope(self):
        first=t.save_checkpoint(self.db,snapshot(),"demo",REV)
        second=t.save_checkpoint(self.db,snapshot(),"demo",REV)
        self.assertEqual(first,second)
        self.assertEqual(len(intelligence.search(self.db,"demo")),1)
        summary=t.resume_checkpoint(self.db,"demo",REV)
        self.assertEqual(summary["id"],first["id"])
        self.assertNotIn("snapshot",summary)
        self.assertEqual(t.resume_checkpoint(self.db,"demo",REV,True)["snapshot"],snapshot())
        self.assertEqual(t.resume_checkpoint(self.db,"other",REV)["decision"],"NO_CHECKPOINT")
        self.assertEqual(t.resume_checkpoint(self.db,"demo","b"*40)["decision"],"NO_CHECKPOINT")

    def test_latest_checkpoint(self):
        t.save_checkpoint(self.db,snapshot(),"demo",REV)
        updated=snapshot(next_action="Review updated results")
        new=t.save_checkpoint(self.db,updated,"demo",REV)
        self.assertEqual(t.resume_checkpoint(self.db,"demo",REV,True)["id"],new["id"])

    def test_refuse_wrong_project_and_revision(self):
        for project, revision in (("other", REV), ("demo","b"*40)):
            with self.assertRaises(ValueError):
                t.save_checkpoint(self.db,snapshot(),project,revision)
        self.assertEqual(intelligence.search(self.db,"demo"),[])

    def test_tampered_checkpoint_refused(self):
        t.save_checkpoint(self.db,snapshot(),"demo",REV)
        with intelligence.connect(self.db) as db:
            db.execute("UPDATE records SET body=replace(body,'Reviewed plan','Changed plan')")
        with self.assertRaises(ValueError):
            t.resume_checkpoint(self.db,"demo",REV)

    def test_local_team_job(self):
        job=r.enqueue(self.queue,"demo",REV,"team-plan","team-coordination")
        self.assertEqual(r.enqueue(self.queue,"demo",REV,"team-plan","team-coordination"),job)
        self.assertEqual(r.run_one(self.queue,"other",REV,"worker")["state"],"idle")
        done=r.run_one(self.queue,"demo",REV,"worker")
        receipt=done["receipt"]["payload"]
        self.assertEqual(done["state"],"done")
        self.assertEqual(receipt["result"]["workflow"],"team-coordination")
        self.assertFalse(receipt["external_actions"])
        self.assertEqual(r.evidence(self.queue,"demo",REV,job["job_id"])["receipt"],done["receipt"])
        with self.assertRaises(ValueError):
            r.enqueue(self.queue,"demo",REV,"team-plan","unknown")

    def policy(self,name="codex",**updates):
        return {"name":name,"cost":"0","authorized":True,"verified":True,"healthy":True,
                "local_inference":True,"capabilities":["hyper-router","agent-handoff-contract","knowledge-memory"],**updates}

    @patch("scripts.team_workflow.agent_catalog.catalog")
    def test_evidence_and_policy_intersection(self, mock):
        skills=self.policy()["capabilities"]
        mock.return_value={"codex":{"available":[{"name":x} for x in skills]},
                           "pi":{"available":[{"name":x} for x in skills[:-1]]}}
        result=t.propose_routes("team-coordination",Path("synthetic"),{},[self.policy(),self.policy("pi")],"public",0)
        self.assertEqual(result["candidates"],["codex"])
        self.assertFalse(result["fallback_allowed"])
        self.assertFalse(result["authorization_granted"])
        self.assertFalse(result["automatic_execution"])

    @patch("scripts.team_workflow.agent_catalog.catalog")
    def test_fallback_candidate_only(self,mock):
        skills=self.policy()["capabilities"]
        mock.return_value={agent:{"available":[{"name":x} for x in skills]} for agent in ("codex","pi")}
        result=t.propose_routes("team-coordination",Path("synthetic"),{},[self.policy(),self.policy("pi")],"private",0)
        self.assertEqual(result["candidates"],["codex","pi"])
        self.assertTrue(result["fallback_allowed"])
        self.assertFalse(result["external_actions"])
        self.assertEqual(result["decision"],"REVIEW_ONLY")

    @patch("scripts.team_workflow.agent_catalog.catalog")
    def test_no_automatic_retry_after_effect(self,mock):
        for kw in ({"partial":True},{"side_effect":True},{"partial":"false"}):
            result=t.propose_routes("team-coordination",Path("synthetic"),{},[self.policy()],"public",0,**kw)
            self.assertEqual(result["decision"],"NO_GO")
            self.assertEqual(result["candidates"],[])
        mock.assert_not_called()

    @patch("scripts.team_workflow.agent_catalog.catalog")
    def test_policy_approved_no_native_evidence(self,mock):
        mock.return_value={"codex":{"available":[]}}
        result=t.propose_routes("team-coordination",Path("synthetic"),{},[self.policy()],"public",0)
        self.assertEqual(result["decision"],"NO_GO")

    @patch("scripts.team_workflow.agent_catalog.catalog")
    def test_budget_privacy_or_authorization_blocks(self,mock):
        for policy in (self.policy(cost="1"),self.policy(authorized=False),self.policy(local_inference=False)):
            result=t.propose_routes("team-coordination",Path("synthetic"),{},[policy],"private",0)
            self.assertEqual(result["decision"],"NO_GO")
        mock.assert_not_called()

    def test_duplicate_policy_rejected(self):
        with self.assertRaises(ValueError):
            t.propose_routes("team-coordination",Path("synthetic"),{},[self.policy(),self.policy()],"public",0)
