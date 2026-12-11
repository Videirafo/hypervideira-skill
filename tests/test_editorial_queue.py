import tempfile
import unittest
from pathlib import Path
from scripts.editorial_queue import connect, enqueue, transition, list_jobs
from scripts.editorial_review import revision

class QueueTests(unittest.TestCase):
    def test_persistence_and_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"queue.db"
            content = {"brief":"Demo"}
            job = {"content":content,"job_id":revision(content),"dispatch":"not_authorized","cost_ceiling":0}
            db = connect(path)
            key = enqueue(db, job)
            enqueue(db, job)
            self.assertEqual(len(list_jobs(db)),1)
            self.assertTrue(transition(db,key,"draft","rendering"))
            self.assertFalse(transition(db,key,"draft","rendering"))
            db.close()
            db = connect(path)
            self.assertEqual(list_jobs(db)[0]["status"],"rendering")
            self.assertTrue(transition(db,key,"rendering","review"))
            with self.assertRaises(ValueError):
                transition(db,key,"review","published")
            db.close()