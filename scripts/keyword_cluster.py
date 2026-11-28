#!/usr/bin/env python3
"""Keyword Intelligence + Search Intent (no paid data): clusters a blog's own titles by shared terms,
classifies intent by rules, flags possible cannibalization (near-identical titles). Volume/difficulty are ALWAYS UNKNOWN here
(no keyword provider connected). Input: content_audit JSON. Output DATABASE/keywords/keyword_map.json"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
STOP = set("the a an and or of to in for on with is are how what why when do does your you i my best 2025 2026 vs من في على عن إلى الى ما هو هي كيف لماذا هل مع أو او و ثم لا أن ان".split())
INTENT_RULES = [("commercial", r"\b(best|vs|review|compare|alternatives?|pricing|price)\b|أفضل|مقارنة|مراجعة|بديل"),
                ("transactional", r"\b(buy|download|coupon|discount|free trial|sign up)\b|شراء|تحميل|تنزيل|خصم"),
                ("informational", r"\b(how|what|why|guide|tutorial|tips|explained|checklist|plan)\b|\?|كيف|ما |لماذا|هل|دليل|شرح|نصائح|\؟")]
def intent(t):
    for name, rx in INTENT_RULES:
        if re.search(rx, t, re.I): return name
    return "informational (default, INFERRED)"
def toks(t): return {w for w in re.findall(r"[\w\u0600-\u06FF]{3,}", t.lower()) if w not in STOP}
def jac(a, b): return len(a & b) / max(1, len(a | b))
def main(path):
    posts = json.load(open(path))["posts"]; items = [(p["title"], p["url"], toks(p["title"])) for p in posts]
    clusters = []
    for t, u, k in items:
        for c in clusters:
            if jac(k, c["terms"]) >= 0.2: c["items"].append((t, u)); c["terms"] |= k; break
        else: clusters.append({"terms": set(k), "items": [(t, u)]})
    canni = [(a[0], b[0], round(jac(a[2], b[2]), 2)) for i, a in enumerate(items) for b in items[i + 1:] if jac(a[2], b[2]) >= 0.6]
    out = {"source": path, "label": "INFERRED", "note": "clusters from the site's own titles; volume/difficulty UNKNOWN (no keyword provider)",
           "clusters": [{"topic_terms": sorted(c["terms"])[:6], "posts": [{"title": t, "url": u, "intent": intent(t)} for t, u in c["items"]],
                         "search_volume": None, "keyword_difficulty": None, "metrics_label": "UNKNOWN"} for c in clusters],
           "cannibalization_warnings": [{"a": a, "b": b, "similarity": s, "label": "INFERRED"} for a, b, s in canni]}
    o = ROOT / "DATABASE" / "keywords" / "keyword_map.json"; o.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({"posts": len(items), "clusters": len(clusters), "cannibalization_warnings": len(canni)}))
if __name__ == "__main__": main(sys.argv[1])
