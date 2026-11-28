import json, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[2]
class T(unittest.TestCase):
    def test_nine_agents_with_specs(self):
        reg = json.loads((R / "CONFIG" / "agent_registry.json").read_text()); self.assertEqual(len(reg), 9)
        for a in reg: self.assertTrue((R / "AGENTS" / f"{a['slug']}.md").exists(), a["slug"])
    def test_environment_has_no_unverified_available_claims(self):
        e = json.loads((R / "CONFIG" / "environment.json").read_text())["capabilities"]
        for k in ("google_search_console", "ga4", "bing_webmaster", "ai_citation_apis"): self.assertTrue(e[k].startswith("UNAVAILABLE"), k)
    def test_schedules_not_claimed_unless_verified(self):
        p = R / "CONFIG" / "schedules.json"
        if p.exists():
            for s in json.loads(p.read_text())["schedules"]: self.assertIn(s["status"], ("verified_active", "planned_not_active"))
if __name__ == "__main__": unittest.main()
