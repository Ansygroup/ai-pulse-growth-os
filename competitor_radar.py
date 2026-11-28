#!/usr/bin/env python3
"""Competitor radar. Reads DATABASE/competitors/discovery_raw.json (real search results),
classifies with transparent heuristics (labelled as such), snapshots each homepage
(title, latest sitemap lastmod, url count when available) and diffs against the previous snapshot.
Outputs competitor_database.json and competitor_changes.json."""
import json, re, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
D = Path(__file__).resolve().parent.parent / "DATABASE" / "competitors"
UA = {"User-Agent": "Mozilla/5.0 ai-pulse-growth-os-radar/1.0"}

def classify(dom, titles):
    t = " ".join(titles).lower()
    if any(k in t for k in ("directory", "database", "index", "all 2", "ranked")) and "review" not in t[:40]:
        return "AI tool directory"
    if dom in ("techradar.com", "g2.com", "learn.g2.com", "technologyadvice.com"): return "Review platform / publisher"
    if any(k in t for k in ("news", "daily", "herald", "digest")): return "Technology publisher (AI news)"
    if any(k in t for k in ("review", "compar", "pricing")): return "Specialist blog (reviews/comparisons)"
    return "Unclassified"

def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
            return r.read(300000).decode("utf-8", "replace")
    except Exception:
        return None

def snap(c):
    h = get("https://" + c["domain"] + "/")
    s = {"domain": c["domain"], "reachable": h is not None}
    if h:
        m = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
        s["title"] = (m.group(1).strip() if m else "")[:160]
        s["home_hash"] = hashlib.sha1(h.encode()).hexdigest()[:12]
        sm = get("https://" + c["domain"] + "/sitemap.xml")
        if sm:
            locs = re.findall(r"<loc>", sm); mods = re.findall(r"<lastmod>([^<]+)", sm)
            s["sitemap_entries"] = len(locs); s["latest_lastmod"] = max(mods) if mods else None
    return s

def main():
    raw = json.loads((D / "discovery_raw.json").read_text())
    comps = raw["competitors"]
    now = datetime.now(timezone.utc).isoformat()
    with ThreadPoolExecutor(8) as ex:
        snaps = list(ex.map(snap, comps))
    prev_p = D / "snapshot_prev.json"
    prev = {s["domain"]: s for s in json.loads(prev_p.read_text())["snaps"]} if prev_p.exists() else {}
    changes = []
    for s in snaps:
        p = prev.get(s["domain"])
        if p and (p.get("sitemap_entries") != s.get("sitemap_entries") or p.get("latest_lastmod") != s.get("latest_lastmod")):
            changes.append({"domain": s["domain"], "before": p, "after": s})
    db = []
    for c, s in zip(comps, snaps):
        db.append({"domain": c["domain"], "class": classify(c["domain"], c["titles"]),
                   "class_method": "keyword heuristic on search-result titles (review manually)",
                   "found_in_queries": c["queries_hit"], "sample_urls": c["urls"][:3], "snapshot": s})
    (D / "competitor_database.json").write_text(json.dumps({"updated_at": now, "source": raw["method"], "competitors": db}, indent=1))
    (D / "competitor_changes.json").write_text(json.dumps({"checked_at": now, "baseline_run": not prev, "changes": changes}, indent=1))
    prev_p.write_text(json.dumps({"at": now, "snaps": snaps}))
    cls = {}
    for d in db: cls[d["class"]] = cls.get(d["class"], 0) + 1
    print(json.dumps({"competitors": len(db), "reachable": sum(1 for s in snaps if s["reachable"]), "classes": cls, "baseline": not prev}))
main()
