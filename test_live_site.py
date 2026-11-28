"""Checks the latest saved live audit (DATABASE/analytics/seo_audit.json). Hard failures: P0/P1 conditions."""
import json, unittest
from pathlib import Path
A = Path(__file__).resolve().parents[2] / "DATABASE" / "analytics" / "seo_audit.json"
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.a = json.loads(A.read_text())
    def test_sitemap_ok(self): self.assertEqual(self.a["sitemap"]["status"], 200); self.assertGreater(self.a["sitemap"]["url_count"], 100)
    def test_no_noindex_or_http_errors(self):
        bad = [p["url"] for p in self.a["pages"] if "noindex" in p["issues"] or any(i.startswith("http_") for i in p["issues"])]
        self.assertEqual(bad, [])
    def test_titles_descriptions_present(self):
        self.assertEqual(self.a["issue_counts"].get("missing_title", 0), 0)
        self.assertEqual(self.a["issue_counts"].get("missing_description", 0), 0)
    def test_canonicals_and_h1(self):
        for k in ("missing_canonical", "canonical_differs", "h1_count_0"):
            self.assertEqual(self.a["issue_counts"].get(k, 0), 0, k)
    def test_sitemap_listed_in_robots(self): self.assertTrue(self.a["robots"]["sitemaps"])
class Warnings(unittest.TestCase):
    """Known soft issues recorded as expected-failure style warnings (do not hide them)."""
    def test_report_soft_issues(self):
        a = json.loads(A.read_text()); print("\n[WARN] soft issues:", {k: v for k, v in a["issue_counts"].items() if k in ("title_over_70", "description_over_170", "img_missing_alt")}, "| robots blocks /_next/:", a["robots"]["blocks_next_assets"])
if __name__ == "__main__": unittest.main()
