#!/usr/bin/env python3
"""AI Tools database builder/verifier. Stdlib only.

Seed = editorial list of (id, name, company, category, official_url). Everything else is
filled ONLY from fetching the official page: HTTP status, <title>, meta description, timestamp.
Prices are never scraped into 'verified' fields: pricing stays null until a human or a
verified official pricing page extraction is approved (pricing_monitor.json holds candidates).
Usage: tools_db.py verify   (network)   |   tools_db.py build-site (writes static browse/compare pages)
"""
import json, re, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "DATABASE" / "ai_tools"
UA = "ai-pulse-growth-os-verify/1.0"

CATEGORIES = ["AI Writing", "AI Image Generation", "AI Video", "AI Audio", "AI Coding", "AI Agents",
              "AI Automation", "AI Research", "AI Productivity", "AI Marketing", "AI Business",
              "AI Education", "AI Design", "AI Data Analysis"]

# (id, name, company, [categories], official_url, pricing_url_guess)
SEED = [
    ("chatgpt", "ChatGPT", "OpenAI", ["AI Writing", "AI Research", "AI Productivity"], "https://chatgpt.com/", "https://chatgpt.com/pricing"),
    ("claude", "Claude", "Anthropic", ["AI Writing", "AI Coding", "AI Research"], "https://claude.ai/", "https://claude.com/pricing"),
    ("gemini", "Gemini", "Google", ["AI Writing", "AI Research"], "https://gemini.google.com/", None),
    ("perplexity", "Perplexity", "Perplexity AI", ["AI Research"], "https://www.perplexity.ai/", "https://www.perplexity.ai/pro"),
    ("midjourney", "Midjourney", "Midjourney", ["AI Image Generation", "AI Design"], "https://www.midjourney.com/", None),
    ("cursor", "Cursor", "Anysphere", ["AI Coding"], "https://cursor.com/", "https://cursor.com/pricing"),
    ("github-copilot", "GitHub Copilot", "GitHub", ["AI Coding"], "https://github.com/features/copilot", "https://github.com/features/copilot/plans"),
    ("elevenlabs", "ElevenLabs", "ElevenLabs", ["AI Audio"], "https://elevenlabs.io/", "https://elevenlabs.io/pricing"),
    ("runway", "Runway", "Runway AI", ["AI Video", "AI Design"], "https://runwayml.com/", "https://runwayml.com/pricing"),
    ("suno", "Suno", "Suno", ["AI Audio"], "https://suno.com/", None),
    ("notion-ai", "Notion AI", "Notion Labs", ["AI Productivity", "AI Writing"], "https://www.notion.com/product/ai", "https://www.notion.com/pricing"),
    ("canva", "Canva (Magic Studio)", "Canva", ["AI Design", "AI Marketing"], "https://www.canva.com/", "https://www.canva.com/pricing/"),
    ("zapier", "Zapier", "Zapier", ["AI Automation", "AI Agents"], "https://zapier.com/", "https://zapier.com/pricing"),
    ("n8n", "n8n", "n8n GmbH", ["AI Automation", "AI Agents"], "https://n8n.io/", "https://n8n.io/pricing/"),
    ("jasper", "Jasper", "Jasper AI", ["AI Marketing", "AI Writing"], "https://www.jasper.ai/", "https://www.jasper.ai/pricing"),
    ("grammarly", "Grammarly", "Grammarly", ["AI Writing", "AI Productivity"], "https://www.grammarly.com/", "https://www.grammarly.com/plans"),
    ("notebooklm", "NotebookLM", "Google", ["AI Research", "AI Education"], "https://notebooklm.google/", None),
    ("replit", "Replit", "Replit", ["AI Coding", "AI Agents"], "https://replit.com/", "https://replit.com/pricing"),
    ("leonardo-ai", "Leonardo.Ai", "Leonardo.Ai", ["AI Image Generation", "AI Design"], "https://leonardo.ai/", None),
    ("descript", "Descript", "Descript", ["AI Video", "AI Audio"], "https://www.descript.com/", "https://www.descript.com/pricing"),
    ("stability-ai", "Stability AI", "Stability AI", ["AI Image Generation"], "https://stability.ai/", None),
    ("julius-ai", "Julius AI", "Julius AI", ["AI Data Analysis"], "https://julius.ai/", "https://julius.ai/pricing"),
    ("khanmigo", "Khanmigo", "Khan Academy", ["AI Education"], "https://www.khanmigo.ai/", None),
    ("hubspot-ai", "HubSpot Breeze AI", "HubSpot", ["AI Business", "AI Marketing"], "https://www.hubspot.com/artificial-intelligence", None),
]


class Meta(HTMLParser):
    def __init__(self):
        super().__init__(); self.title = ""; self._t = False; self.desc = ""; self.og = ""
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "title": self._t = True
        if tag == "meta":
            n = (a.get("name") or a.get("property") or "").lower()
            if n == "description": self.desc = a.get("content", "")
            if n == "og:description" and not self.og: self.og = a.get("content", "")
    def handle_endtag(self, tag):
        if tag == "title": self._t = False
    def handle_data(self, d):
        if self._t: self.title += d


def fetch_meta(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 " + UA, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read(400_000).decode("utf-8", "replace")
            m = Meta(); m.feed(html)
            return {"http_status": r.status, "final_url": r.geturl(), "page_title": m.title.strip(),
                    "page_description": (m.desc or m.og).strip()}
    except urllib.error.HTTPError as e:
        return {"http_status": e.code, "final_url": url, "page_title": "", "page_description": ""}
    except Exception as e:
        return {"http_status": 0, "final_url": url, "page_title": "", "page_description": "", "error": type(e).__name__}


def verify():
    DB.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    def one(s):
        tid, name, co, cats, url, purl = s
        m = fetch_meta(url)
        pm = fetch_meta(purl) if purl else None
        ok = m["http_status"] == 200
        rec = {"id": tid, "name": name, "company": co, "categories": cats, "official_url": url,
               "official_page_title": m["page_title"], "official_description": m["page_description"],
               "last_verified": now if ok else None,
               "verification": {"source": url, "http_status": m["http_status"], "final_url": m["final_url"],
                                "method": "automated fetch of official page; title/description copied from it",
                                "status": "verified_reachable" if ok else "unverified_unreachable_or_blocked"},
               "pricing": {"verified": False, "plans": None, "free_plan": None,
                           "pricing_url": purl, "pricing_page_http_status": pm["http_status"] if pm else None,
                           "note": "No price values stored until verified from the official pricing page."},
               "features": None, "platforms": None, "integrations": None, "docs_url": None,
               "editorial_rating": None, "editorial_rating_note": "None: not hands-on evaluated.",
               "category_assignment": "editorial (maintainer judgment), not from the vendor"}
        return rec
    with ThreadPoolExecutor(6) as ex:
        recs = list(ex.map(one, SEED))
    (DB / "ai_tools_database.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False))
    (DB / "ai_categories.json").write_text(json.dumps(
        {c: [r["id"] for r in recs if c in r["categories"]] for c in CATEGORIES}, indent=1))
    (DB / "tool_verification_log.json").write_text(json.dumps(
        [{"id": r["id"], "at": now, **r["verification"]} for r in recs], indent=1))
    (DB / "pricing_monitor.json").write_text(json.dumps(
        [{"id": r["id"], "pricing_url": r["pricing"]["pricing_url"],
          "pricing_page_http_status": r["pricing"]["pricing_page_http_status"], "checked_at": now,
          "verified_prices": None, "action": "needs manual/approved extraction"} for r in recs], indent=1))
    v = sum(1 for r in recs if r["verification"]["status"] == "verified_reachable")
    print(json.dumps({"tools": len(recs), "verified_reachable": v,
                      "unreachable": [r["id"] for r in recs if r["verification"]["status"] != "verified_reachable"]}))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "verify": verify()
    else: sys.exit("unknown command")
