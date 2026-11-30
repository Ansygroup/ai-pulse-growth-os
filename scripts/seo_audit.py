#!/usr/bin/env python3
"""Read-only technical SEO audit of a live site. Stdlib only.
Writes DATABASE/analytics/seo_audit.json and REPORTS/daily/seo_health_<date>.md.
Usage: seo_audit.py [--site https://aipulsedaily.cc.cd] [--sample 120]
"""
import argparse, json, random, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "ai-pulse-growth-os-audit/1.0 (read-only)"


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url
    except Exception as e:
        return 0, "", url


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""; self.in_title = False; self.meta = {}; self.canonical = None
        self.h1 = 0; self.ld = []; self._ld = False; self._buf = ""; self.links = []
        self.imgs = 0; self.imgs_noalt = 0; self.words = 0; self.in_script = False

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "title": self.in_title = True
        elif tag == "meta" and (a.get("name") or a.get("property")):
            self.meta[(a.get("name") or a.get("property")).lower()] = a.get("content", "")
        elif tag == "link" and a.get("rel") == "canonical": self.canonical = a.get("href")
        elif tag == "h1": self.h1 += 1
        elif tag == "a" and a.get("href"): self.links.append(a["href"])
        elif tag == "img":
            self.imgs += 1
            if not a.get("alt"): self.imgs_noalt += 1
        elif tag == "script":
            self.in_script = True
            if a.get("type") == "application/ld+json": self._ld = True; self._buf = ""

    def handle_endtag(self, tag):
        if tag == "title": self.in_title = False
        if tag == "script":
            if self._ld: self.ld.append(self._buf)
            self._ld = False; self.in_script = False

    def handle_data(self, d):
        if self.in_title: self.title += d
        if self._ld: self._buf += d
        elif not self.in_script: self.words += len(d.split())


def audit_page(url):
    code, html, final = fetch(url)
    res = {"url": url, "status": code, "final_url": final, "issues": []}
    if code != 200:
        res["issues"].append(f"http_{code}")
        return res
    p = P(); p.feed(html)
    t = p.title.strip(); d = p.meta.get("description", "").strip()
    res.update(title=t, title_len=len(t), description_len=len(d), h1_count=p.h1,
               canonical=p.canonical, words=p.words, images=p.imgs,
               images_without_alt=p.imgs_noalt, robots=p.meta.get("robots", ""))
    if not t: res["issues"].append("missing_title")
    elif len(t) > 70: res["issues"].append("title_over_70")
    if not d: res["issues"].append("missing_description")
    elif len(d) > 170: res["issues"].append("description_over_170")
    if p.h1 != 1: res["issues"].append(f"h1_count_{p.h1}")
    if not p.canonical: res["issues"].append("missing_canonical")
    elif p.canonical.rstrip("/") != url.rstrip("/"): res["issues"].append("canonical_differs")
    if "noindex" in res["robots"].lower(): res["issues"].append("noindex")
    types = []
    for blob in p.ld:
        try:
            j = json.loads(blob)
            for n in (j if isinstance(j, list) else j.get("@graph", [j])):
                types.append(n.get("@type"))
        except Exception:
            res["issues"].append("jsonld_parse_error")
    res["jsonld_types"] = types
    if not types: res["issues"].append("no_jsonld")
    if p.imgs_noalt: res["issues"].append("img_missing_alt")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="https://aipulsedaily.cc.cd")
    ap.add_argument("--sample", type=int, default=120)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    site = a.site.rstrip("/")
    out = {"site": site, "run_at": datetime.now(timezone.utc).isoformat(), "data_class": "ACTUAL"}
    code, sm, _ = fetch(site + "/sitemap.xml")
    urls = re.findall(r"<loc>([^<]+)</loc>", sm)
    out["sitemap"] = {"status": code, "url_count": len(urls)}
    code, robots, _ = fetch(site + "/robots.txt")
    out["robots"] = {"status": code, "blocks_next_assets": "Disallow: /_next/" in robots,
                     "sitemaps": re.findall(r"(?im)^sitemap:\s*(\S+)", robots)}
    code, llms, _ = fetch(site + "/llms.txt")
    out["llms_txt"] = {"status": code, "note": "optional convention, not a ranking factor"}
    # stratified sample by first path segment
    groups = {}
    for u in urls:
        seg = u.replace(site, "").strip("/").split("/")[0] or "home"
        groups.setdefault(seg, []).append(u)
    rnd = random.Random(a.seed); sample = []
    per = max(3, a.sample // max(1, len(groups)))
    for seg, us in groups.items():
        sample += rnd.sample(us, min(per, len(us)))
    sample = sample[: a.sample]
    with ThreadPoolExecutor(8) as ex:
        pages = list(ex.map(audit_page, sample))
    out["pages_checked"] = len(pages)
    counts = {}
    for p in pages:
        for i in p["issues"]: counts[i] = counts.get(i, 0) + 1
    out["issue_counts"] = dict(sorted(counts.items(), key=lambda x: -x[1]))
    out["pages"] = pages
    # duplicate titles in sample
    tt = {}
    for p in pages:
        if p.get("title"): tt.setdefault(p["title"], []).append(p["url"])
    out["duplicate_titles"] = {k: v for k, v in tt.items() if len(v) > 1}
    d = ROOT / "DATABASE" / "analytics"; d.mkdir(parents=True, exist_ok=True)
    (d / "seo_audit.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    day = datetime.now().strftime("%Y-%m-%d")
    r = ROOT / "REPORTS" / "daily"; r.mkdir(parents=True, exist_ok=True)
    lines = [f"# SEO health {day} ({site})", "", "Data class: ACTUAL (live fetch, sampled). No Search Console data connected.", "",
             f"- Sitemap URLs: {out['sitemap']['url_count']} (status {out['sitemap']['status']})",
             f"- Pages checked (stratified sample): {len(pages)}",
             f"- robots.txt blocks /_next/ assets: {out['robots']['blocks_next_assets']}",
             f"- llms.txt status: {out['llms_txt']['status']}", "", "## Issue counts (sample)"]
    lines += [f"- {k}: {v}" for k, v in out["issue_counts"].items()] or ["- none"]
    lines += ["", f"Duplicate titles in sample: {len(out['duplicate_titles'])}"]
    (r / f"seo_health_{day}.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"pages_checked": len(pages), "issue_counts": out["issue_counts"],
                      "sitemap": out["sitemap"], "robots": out["robots"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
