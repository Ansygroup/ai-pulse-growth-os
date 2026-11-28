"""Priority task engine backed by SQLite (stdlib only).

Features: unique task IDs, dedupe by (agent, objective-key), P0-P4 priority,
dependencies, resource locks (one writer per resource), bounded retries,
escalation, evidence + rollback fields, and an append-only action log.
"""
import hashlib
import json
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "DATABASE" / "growth_os.sqlite"
MAX_RETRIES = 3
LOCK_TTL = 900  # seconds; stale locks are reclaimable

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks(
  id TEXT PRIMARY KEY, dedupe_key TEXT UNIQUE, agent TEXT NOT NULL,
  objective TEXT NOT NULL, priority INTEGER NOT NULL CHECK(priority BETWEEN 0 AND 4),
  required_tools TEXT, depends_on TEXT, expected_result TEXT, resource TEXT,
  status TEXT NOT NULL DEFAULT 'queued',
  retries INTEGER NOT NULL DEFAULT 0, test_result TEXT, evidence TEXT,
  rollback TEXT, created_at REAL, updated_at REAL
);
CREATE TABLE IF NOT EXISTS locks(resource TEXT PRIMARY KEY, task_id TEXT, acquired_at REAL);
CREATE TABLE IF NOT EXISTS action_log(ts REAL, task_id TEXT, agent TEXT, event TEXT, detail TEXT);
"""
STATUSES = {"queued", "running", "done", "failed", "escalated", "blocked"}


def connect(path=None):
    p = Path(path) if path else DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def _log(c, task_id, agent, event, detail=""):
    c.execute("INSERT INTO action_log VALUES(?,?,?,?,?)", (time.time(), task_id, agent, event, detail))


def add_task(c, agent, objective, priority, key=None, tools=(), depends_on=(),
             expected="", resource=None, rollback=""):
    """Returns (task_id, created). Duplicate (agent,key) returns the existing id."""
    key = key or objective
    dk = hashlib.sha1(f"{agent}|{key}".encode()).hexdigest()
    row = c.execute("SELECT id FROM tasks WHERE dedupe_key=?", (dk,)).fetchone()
    if row:
        return row["id"], False
    tid = "T-" + dk[:10]
    now = time.time()
    c.execute(
        "INSERT INTO tasks(id,dedupe_key,agent,objective,priority,required_tools,depends_on,"
        "expected_result,resource,rollback,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (tid, dk, agent, objective, priority, json.dumps(list(tools)), json.dumps(list(depends_on)),
         expected, resource, rollback, now, now))
    _log(c, tid, agent, "created", objective)
    c.commit()
    return tid, True


def _deps_done(c, t):
    for d in json.loads(t["depends_on"] or "[]"):
        r = c.execute("SELECT status FROM tasks WHERE id=?", (d,)).fetchone()
        if not r or r["status"] != "done":
            return False
    return True


def _acquire(c, resource, task_id):
    if not resource:
        return True
    now = time.time()
    row = c.execute("SELECT * FROM locks WHERE resource=?", (resource,)).fetchone()
    if row and row["task_id"] != task_id and now - row["acquired_at"] < LOCK_TTL:
        return False
    c.execute("INSERT OR REPLACE INTO locks VALUES(?,?,?)", (resource, task_id, now))
    return True


def release(c, resource, task_id):
    if resource:
        c.execute("DELETE FROM locks WHERE resource=? AND task_id=?", (resource, task_id))


def next_task(c):
    """Highest-priority runnable task with deps done and its resource lock free; marks it running."""
    rows = c.execute("SELECT * FROM tasks WHERE status='queued' ORDER BY priority, created_at").fetchall()
    for t in rows:
        if not _deps_done(c, t):
            continue
        if not _acquire(c, t["resource"], t["id"]):
            continue
        c.execute("UPDATE tasks SET status='running',updated_at=? WHERE id=?", (time.time(), t["id"]))
        _log(c, t["id"], t["agent"], "started")
        c.commit()
        return dict(t)
    return None


def complete(c, tid, ok, evidence="", test_result="", transient=False):
    t = c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    now = time.time()
    if ok:
        status = "done"
    elif transient and t["retries"] + 1 < MAX_RETRIES:
        status = "queued"
    elif transient:
        status = "escalated"  # bounded retries exhausted
    else:
        status = "failed"
    c.execute("UPDATE tasks SET status=?,retries=retries+?,evidence=?,test_result=?,updated_at=? WHERE id=?",
              (status, 0 if ok else 1, evidence, test_result, now, tid))
    release(c, t["resource"], tid)
    _log(c, tid, t["agent"], status, evidence[:300])
    c.commit()
    return status


def run(c, handlers, limit=100):
    """Process queue with handlers {agent: fn(task)->(ok, evidence, test_result)}. Returns summary."""
    out = []
    for _ in range(limit):
        t = next_task(c)
        if not t:
            break
        h = handlers.get(t["agent"])
        if not h:
            complete(c, t["id"], False, evidence="no handler registered")
            out.append((t["id"], "failed"))
            continue
        try:
            ok, ev, tr = h(t)
            out.append((t["id"], complete(c, t["id"], ok, ev, tr)))
        except TimeoutError as e:
            out.append((t["id"], complete(c, t["id"], False, str(e), transient=True)))
        except Exception as e:  # persistent failure
            out.append((t["id"], complete(c, t["id"], False, f"{type(e).__name__}: {e}")))
    return out


def stats(c):
    rows = c.execute("SELECT status, COUNT(*) n FROM tasks GROUP BY status").fetchall()
    return {r["status"]: r["n"] for r in rows}
