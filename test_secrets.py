import re, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PAT = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:password|secret|api[_-]?key)\s*[:=]\s*['\"][^'\"]{8,})")
class T(unittest.TestCase):
    def test_no_secrets_in_repo(self):
        hits = []
        for f in ROOT.rglob("*"):
            if f.is_file() and ".git" not in f.parts and f.suffix in (".py", ".json", ".md", ".txt", ".sh", ".yml") and f.name != "test_secrets.py":
                for m in PAT.finditer(f.read_text(errors="ignore")): hits.append((str(f.relative_to(ROOT)), m.group(0)[:12]))
        self.assertEqual(hits, [])
    def test_no_destructive_sql(self):
        for f in (ROOT / "core").glob("*.py"):
            self.assertNotRegex(f.read_text().upper(), r"DROP\s+TABLE")
if __name__ == "__main__": unittest.main()
