import json, unittest
from pathlib import Path
A = Path(__file__).resolve().parents[2] / "DATABASE" / "analytics" / "seo_audit.json"
class T(unittest.TestCase):
    def test_jsonld_parses_everywhere(self):
        a = json.loads(A.read_text()); self.assertEqual(a["issue_counts"].get("jsonld_parse_error", 0), 0)
    def test_no_fabricated_ratings_in_types(self):
        a = json.loads(A.read_text())
        for p in a["pages"]:
            for t in p.get("jsonld_types", []): self.assertNotIn(t, ("AggregateRating", "Review"), p["url"])
    def test_articles_have_article_type(self):
        a = json.loads(A.read_text())
        posts = [p for p in a["pages"] if "/posts/" in p["url"]]
        self.assertTrue(posts)
        missing = [p["url"] for p in posts if not any(t in ("Article", "NewsArticle", "BlogPosting") for t in p.get("jsonld_types", []) if isinstance(t, str))]
        self.assertEqual(missing, [])
if __name__ == "__main__": unittest.main()
