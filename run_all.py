#!/usr/bin/env python3
"""Runs the test suite (machine-readable report) and feeds failures into the task engine."""
import json, subprocess, sys, unittest, time
from pathlib import Path
from core import taskengine as te
ROOT = Path(__file__).resolve().parent
def main():
    sys.path.insert(0, str(ROOT))
    suite = unittest.TestSuite()
    for f in sorted((ROOT / "tests").rglob("test_*.py")):
        sys.path.insert(0, str(f.parent))
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName(f.stem))
    res = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
    fails = [(str(t).split(" ")[0] + " " + str(t).split("(")[-1].rstrip(")"), m.strip().splitlines()[-1]) for t, m in res.failures + res.errors]
    rep = {"ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tests_run": res.testsRun, "failures": len(res.failures),
           "errors": len(res.errors), "passed": res.testsRun - len(res.failures) - len(res.errors), "failed_tests": fails}
    (ROOT / "REPORTS" / "daily").mkdir(parents=True, exist_ok=True)
    (ROOT / "REPORTS" / "daily" / "test_report.json").write_text(json.dumps(rep, indent=1))
    c = te.connect()
    for name, msg in fails:
        te.add_task(c, "quality_security", f"Fix failing test: {name}", 1, key=name, expected="test passes", evidence=None) if False else te.add_task(c, "quality_security", f"Fix failing test: {name} ({msg[:120]})", 1, key=name, expected="test passes")
    rep["task_stats"] = te.stats(c)
    print(json.dumps(rep, indent=1)); sys.exit(1 if fails else 0)
if __name__ == "__main__": main()
