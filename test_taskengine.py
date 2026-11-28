import sys, tempfile, unittest, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core import taskengine as te

class T(unittest.TestCase):
    def setUp(self): self.c = te.connect(tempfile.mktemp(suffix=".sqlite"))
    def test_dedupe(self):
        a, n1 = te.add_task(self.c, "seo", "x", 2); b, n2 = te.add_task(self.c, "seo", "x", 2)
        self.assertEqual(a, b); self.assertTrue(n1); self.assertFalse(n2)
    def test_priority_order(self):
        te.add_task(self.c, "a", "low", 3); te.add_task(self.c, "a", "crit", 0)
        self.assertEqual(te.next_task(self.c)["objective"], "crit")
    def test_lock_blocks_second_writer(self):
        te.add_task(self.c, "a", "t1", 1, resource="site/file"); te.add_task(self.c, "b", "t2", 1, resource="site/file")
        first = te.next_task(self.c); self.assertIsNotNone(first)
        self.assertIsNone(te.next_task(self.c))  # t2 blocked by lock
        te.complete(self.c, first["id"], True)
        self.assertIsNotNone(te.next_task(self.c))
    def test_dependency(self):
        d, _ = te.add_task(self.c, "a", "dep", 2); te.add_task(self.c, "a", "child", 0, depends_on=[d])
        self.assertEqual(te.next_task(self.c)["objective"], "dep")
    def test_bounded_retries_then_escalate(self):
        t, _ = te.add_task(self.c, "a", "flaky", 1); st = None
        for _ in range(te.MAX_RETRIES):
            task = te.next_task(self.c); st = te.complete(self.c, task["id"], False, transient=True)
        self.assertEqual(st, "escalated")
if __name__ == "__main__": unittest.main()
