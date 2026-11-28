#!/usr/bin/env python3
"""Ranking & Growth Monitor: compares two Search Console page exports (CSV: Page,Clicks,Impressions,CTR,Position).
Records periods and sources, computes valid differences, never states causes (explanations = hypotheses)."""
import csv, json, sys
def load(p):
    d = {}
    for r in csv.DictReader(open(p, encoding="utf-8")):
        k = r.get("Page") or r.get("Top pages")
        d[k] = {"clicks": float(r["Clicks"]), "impressions": float(r["Impressions"]), "position": float(r["Position"])}
    return d
def compare(prev, cur, prev_label, cur_label):
    out = {"periods": {"previous": prev_label, "current": cur_label}, "source": "Search Console CSV export (user-supplied)", "label": "OBSERVED", "pages": []}
    for p in sorted(set(prev) | set(cur)):
        a, b = prev.get(p), cur.get(p)
        if not a or not b: out["pages"].append({"page": p, "status": "only in " + ("current" if b else "previous")}); continue
        out["pages"].append({"page": p, "clicks_delta": b["clicks"] - a["clicks"], "impressions_delta": b["impressions"] - a["impressions"],
                             "position_delta": round(b["position"] - a["position"], 2),
                             "ctr_prev": round(a["clicks"] / a["impressions"], 4) if a["impressions"] else None,
                             "ctr_cur": round(b["clicks"] / b["impressions"], 4) if b["impressions"] else None})
    out["declining"] = [x["page"] for x in out["pages"] if x.get("clicks_delta", 0) < 0]
    out["causation"] = "NOT established: deltas are correlations; hypotheses must be tested with an observation window (INFERRED)"
    return out
if __name__ == "__main__":
    print(json.dumps(compare(load(sys.argv[1]), load(sys.argv[2]), sys.argv[3], sys.argv[4]), indent=1))
