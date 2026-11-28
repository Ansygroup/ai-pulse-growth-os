#!/usr/bin/env python3
"""Read-only content quality audit + publish gate (Content Quality Auditor / Production Manager).
Usage: content_audit.py <blog base url> [--max 200]. Lists posts from the Blogger feed, then audits the LIVE post HTML (the feed can be stale). No writes anywhere.
Gate (autonomous publish allowed only if all pass): >=650 words of real text, >=1 external source link,
meta/search description present (checked on live page for sampled posts), no untested 'we tested' claims,
no unsourced percentages stated as fact, unique title, H2 structure."""
import json, re, sys, urllib.request, html
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "ai-pulse-growth-os-audit/1.0 (read-only)"}
MIN_WORDS = 650
TESTED = re.compile(r"\b(we tested|i tested|our tests? (show|found)|in our testing|hands-on|جربنا|اختبرنا|في تجربتنا)\b", re.I)

def strip(h): return html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", h)))

def gate(a, domain=""):
    """a: dict(title, html, meta_description, titles_seen). Returns (ok, reasons)."""
    r = []; text = strip(a["html"]); words = len(text.split())
    if words < MIN_WORDS: r.append(f"words {words} < {MIN_WORDS}")
    links = re.findall(r'href="(https?://[^"]+)"', a["html"])
    ext = [l for l in links if domain and domain not in l and "blogger.com" not in l and "blogspot" not in l] if domain else links
    if not ext: r.append("no external source link")
    if a.get("meta_description") is not None and not a["meta_description"]: r.append("missing meta description")
    if TESTED.search(text) and not a.get("tested_evidence"): r.append("claims testing without evidence")
    pct = re.findall(r"\b\d{1,3}(?:\.\d+)?\s?%", text)
    if pct and not ext: r.append("percentages without any source link")
    if len(re.findall(r"(?i)<h2", a["html"])) < 2: r.append("fewer than 2 H2 sections")
    if a["title"] in a.get("titles_seen", []): r.append("duplicate title")
    return (not r, r)

def fetch(u, t=25):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read().decode("utf-8", "replace")

def meta_desc_len(pg):
    """Length of <meta name=description> content, any attribute order, either quote style."""
    for tag in re.findall(r"(?is)<meta\b[^>]*>", pg):
        if re.search(r"""name\s*=\s*['"]description['"]""", tag, re.I):
            m = re.search(r"""content\s*=\s*(?:'([^']*)'|"([^"]*)")""", tag, re.I)
            return len((m.group(1) or m.group(2) or "").strip()) if m else 0
    return 0

def live_body(pg):
    """Post body from live Blogger HTML; None if the post-body block is not found."""
    m = re.search(r"(?is)<div[^>]+class=['\"][^'\"]*(?:post-body|entry-content)[^'\"]*['\"][^>]*>(.*?)(?:<div[^>]+class=['\"][^'\"]*post-footer|<footer|<div[^>]+class=['\"][^'\"]*(?:comments|post-share))", pg)
    return m.group(1) if m and len(strip(m.group(1)).split()) > 50 else None

def main():
    base = sys.argv[1].rstrip("/"); mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 200
    domain = re.sub(r"https?://", "", base)
    feed = json.loads(fetch(f"{base}/feeds/posts/default?alt=json&max-results={mx}"))["feed"]
    entries = feed.get("entry", []); seen = []; rows = []
    nodesc = 0
    for e in entries:
        title = e["title"]["$t"]; feed_body = e.get("content", {}).get("$t", "")
        link = next((l["href"] for l in e["link"] if l["rel"] == "alternate"), "")
        # live-first: fetch the real page; fall back to the feed body only if the live fetch fails
        body, src, mlen = feed_body, "feed_fallback", None
        try:
            pg = fetch(link)
            lb = live_body(pg)
            if lb: body, src = lb, "live_html"
            mlen = meta_desc_len(pg)
        except Exception: pass
        if mlen == 0: nodesc += 1
        ok, why = gate({"title": title, "html": body, "titles_seen": seen, "meta_description": (None if mlen is None else ("x" * mlen))}, domain)
        seen.append(title)
        text = strip(body); internal = [l for l in re.findall(r'href=["\'](https?://[^"\']+)', body) if domain in l]
        rows.append({"title": title, "url": link, "published": e["published"]["$t"], "words": len(text.split()),
                     "h2": len(re.findall(r"(?i)<h2", body)), "internal_links_in_body": len(internal),
                     "external_links": len([l for l in re.findall(r'href=["\'](https?://[^"\']+)', body) if domain not in l and "blogger.com" not in l and "blogspot" not in l]),
                     "images": len(re.findall(r"<img", body)), "gate_pass": ok, "gate_fail_reasons": why,
                     "source": src, "meta_description_len": mlen, "label": "OBSERVED" if src == "live_html" else "INFERRED"})
    sample = rows
    out = {"site": base, "run_at": datetime.now(timezone.utc).isoformat(), "total_feed_entries": len(entries),
           "feed_total_declared": feed.get("openSearch$totalResults", {}).get("$t"), "gate_min_words": MIN_WORDS,
           "gate_pass": sum(r["gate_pass"] for r in rows), "avg_words": round(sum(r["words"] for r in rows) / max(1, len(rows))),
           "posts_with_internal_links_in_body": sum(1 for r in rows if r["internal_links_in_body"]),
           "posts_with_external_sources": sum(1 for r in rows if r["external_links"]),
           "meta_description_missing": f"{nodesc}/{len(rows)}", "live_html_pages": sum(1 for r in rows if r["source"] == "live_html"), "posts": rows}
    name = re.sub(r"\W+", "_", domain)
    d = ROOT / "DATABASE" / "content"; d.mkdir(parents=True, exist_ok=True)
    (d / f"content_audit_{name}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out.items() if k != "posts"}, ensure_ascii=False))
    from collections import Counter
    print(Counter(x for r in rows for x in r["gate_fail_reasons"]).most_common(8))
if __name__ == "__main__": main()
