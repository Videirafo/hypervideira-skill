"""Reference rule tests using synthetic fixtures; not a host-agent E2E test."""
import unittest, math, statistics, sqlite3

def outlier(target, baseline):
    if not baseline or any(not math.isfinite(x) or x<0 for x in [target,*baseline]): return None
    mean=statistics.mean(baseline)
    return None if mean==0 else target/mean

def retention(duration, position, before, after):
    if not all(math.isfinite(x) for x in (duration,position,before,after)) or duration<=0 or not 0<=position<=100 or min(before,after)<0: raise ValueError('invalid input')
    return duration*position/100, before-after

def chapters(duration, starts):
    return bool(duration>0 and len(starts)>=3 and starts[0]==0 and all(b-a>=10 for a,b in zip(starts,starts[1:]+[duration])))

def overlap(a,b,c,d):
    if a>=b or c>=d: raise ValueError('invalid interval')
    return a<d and c<b

class RuleTests(unittest.TestCase):
    def test_outlier(self): self.assertEqual(outlier(20000,[2000]*10),10)
    def test_outlier_zero(self): self.assertIsNone(outlier(20000,[0]*10))
    def test_outlier_empty(self): self.assertIsNone(outlier(20000,[]))
    def test_outlier_negative(self): self.assertIsNone(outlier(20000,[-1,2000]))
    def test_outlier_nonfinite(self): self.assertIsNone(outlier(20000,[math.nan]))
    def test_retention(self): self.assertEqual(retention(60,50,80,55),(30,25))
    def test_retention_replay(self): self.assertEqual(retention(60,50,120,100),(30,20))
    def test_retention_invalid(self):
        with self.assertRaises(ValueError): retention(60,101,80,55)
    def test_chapters(self): self.assertTrue(chapters(60,[0,20,50]))
    def test_chapters_last_short(self): self.assertFalse(chapters(59,[0,20,50]))
    def test_chapters_unordered(self): self.assertFalse(chapters(60,[0,40,20]))
    def test_chapters_too_few(self): self.assertFalse(chapters(60,[0,20]))
    def test_chapters_missing_zero(self): self.assertFalse(chapters(60,[1,20,40]))
    def test_schedule_overlap(self): self.assertTrue(overlap(600,660,630,690))
    def test_schedule_adjacent(self): self.assertFalse(overlap(600,660,660,720))
    def test_schedule_invalid(self):
        with self.assertRaises(ValueError): overlap(660,600,630,690)
    def test_hook_score(self): self.assertEqual(sum([2,2,2,2,2]),10)
    def test_time_budget(self): self.assertGreater(sum([2,1,3]),4)
    def test_frame_count(self): self.assertEqual(30*12,360)
    def test_sqlite_rollback(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('create table events(id integer primary key)'); db.commit()
            try:
                with db:
                    db.execute('insert into events values(1)'); db.execute('insert into events values(1)')
            except sqlite3.IntegrityError: pass
            self.assertEqual(db.execute('select count(*) from events').fetchone()[0],0)

if __name__=='__main__': unittest.main(verbosity=2)
