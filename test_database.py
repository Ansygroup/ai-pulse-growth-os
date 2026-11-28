import json, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[2] / "DATABASE"
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T")
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = json.loads((R / "ai_tools" / "ai_tools_database.json").read_text())
        cls.cats = json.loads((R / "ai_tools" / "ai_categories.json").read_text())
    def test_unique_ids(self):
        ids = [r["id"] for r in self.db]; self.assertEqual(len(ids), len(set(ids)))
    def test_unique_domains(self):
        d = [re.sub(r"^https?://(www\.)?", "", r["official_url"]).split("/")[0] for r in self.db]
        self.assertEqual(len(d), len(set(d)))
    def test_official_urls_https(self):
        for r in self.db: self.assertTrue(r["official_url"].startswith("https://"), r["id"])
    def test_categories_valid(self):
        for r in self.db:
            self.assertTrue(r["categories"]); 
            for c in r["categories"]: self.assertIn(c, self.cats, r["id"])
    def test_provenance_and_timestamps(self):
        for r in self.db:
            self.assertTrue(r["verification"]["source"], r["id"])
            if r["verification"]["status"] == "verified_reachable":
                self.assertRegex(r["last_verified"], ISO)
            else:
                self.assertIsNone(r["last_verified"])
    def test_no_unverified_prices_or_ratings(self):
        for r in self.db:
            if not r["pricing"]["verified"]:
                self.assertIsNone(r["pricing"]["plans"], r["id"])
            self.assertIsNone(r["editorial_rating"], r["id"])
    def test_competitor_db_nonempty(self):
        c = json.loads((R / "competitors" / "competitor_database.json").read_text())
        self.assertGreater(len(c["competitors"]), 10)
if __name__ == "__main__": unittest.main()
