#!/usr/bin/env python3
"""Turns real audit findings into queued tasks (deduped)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import taskengine as te
R = Path(__file__).resolve().parent.parent
a = json.loads((R / "DATABASE/analytics/seo_audit.json").read_text())
c = te.connect(); n = 0
def add(*x, **k):
    global n; n += te.add_task(c, *x, **k)[1]
if a["robots"]["blocks_next_assets"]:
    add("technical_engineering", "robots.txt disallows /_next/ (CSS/JS): allow it so Google can render pages", 1, key="robots-next", resource="site:robots.txt", expected="/_next/static not disallowed", rollback="restore previous robots.txt")
ic = a["issue_counts"]
if ic.get("title_over_70"): add("seo_intelligence", f"{ic['title_over_70']} sampled pages have titles over 70 chars: shorten", 2, key="titles-long", resource="site:titles", expected="titles <=70", rollback="git revert")
if ic.get("img_missing_alt"): add("technical_engineering", "Images without alt text on sampled pages", 2, key="img-alt", resource="site:templates")
if ic.get("description_over_170"): add("seo_intelligence", "Meta descriptions over 170 chars", 3, key="desc-long", resource="site:titles")
add("seo_intelligence", "Connect Search Console for aiblogger.us.ci (verify property)", 1, key="gsc", tools=["browser"], expected="real clicks/impressions data", resource="browser:gsc")
add("ai_database", "Extract verified prices from official pricing pages (human-approved method)", 3, key="pricing")
add("ai_database", "Retry tools blocked to bots with alternative official source (docs/press page)", 3, key="blocked-tools")
add("competitor_intelligence", "Weekly competitor diff and content gap report", 3, key="weekly-comp")
add("aeo_geo", "Build citation monitor data source (none verified yet); until then report UNAVAILABLE", 3, key="citations")
add("growth_cro", "Needs GA4 access before any conversion analysis", 3, key="ga4")
print("new tasks:", n, te.stats(c))
