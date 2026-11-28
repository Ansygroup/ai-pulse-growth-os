"""Evidence labels (SEO Intelligence PRO policy). Every finding carries one label.
OBSERVED = verified directly with a tool this run; SOURCED = backed by an external source URL;
INFERRED = reasoned from evidence; UNKNOWN = data unavailable."""
LABELS = ("OBSERVED", "SOURCED", "INFERRED", "UNKNOWN")
NUMERIC_NEEDS_SOURCE = ("search_volume", "keyword_difficulty", "traffic", "position", "backlinks", "clicks", "impressions", "conversions")

def finding(text, label, source=None, **extra):
    if label not in LABELS: raise ValueError("bad label " + label)
    if label == "SOURCED" and not source: raise ValueError("SOURCED needs a source url")
    if label == "OBSERVED" and not source: raise ValueError("OBSERVED needs the tool/url observed")
    return {"finding": text, "label": label, "source": source, **extra}

def metric(name, value=None, source=None):
    """Numbers without a source are never emitted: they become UNKNOWN."""
    if value is None or not source:
        return {"metric": name, "value": None, "label": "UNKNOWN", "note": "no authorized data source"}
    return {"metric": name, "value": value, "label": "OBSERVED", "source": source}

def validate(items):
    bad = []
    for i in items:
        if i.get("label") not in LABELS: bad.append((i, "missing label"))
        elif i["label"] in ("OBSERVED", "SOURCED") and not i.get("source"): bad.append((i, "no source"))
        elif i["label"] == "UNKNOWN" and i.get("value") not in (None, ""): bad.append((i, "UNKNOWN with value"))
    return bad
