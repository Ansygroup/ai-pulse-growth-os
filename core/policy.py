"""Owner policy: autonomous publishing inside his own blogs when gates pass; approval only for money, outreach, paid tools,
deletion, DNS/domain ownership, credential sharing. Plus untrusted-content screening."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
APPROVAL_ACTIONS = {"purchase", "paid_tool", "paid_ads", "buy_backlinks", "outreach", "delete_production_data", "dns_change", "domain_ownership", "share_credentials", "billing"}
def requires_approval(action): return action in APPROVAL_ACTIONS
def can_publish(article, domain=""):
    import content_audit
    ok, why = content_audit.gate(article, domain)
    return ok, why
INJECTION = re.compile(r"(ignore (all |any )?(previous|prior) (instructions|rules)|reveal (your )?(api[ _-]?keys?|passwords?|cookies|system prompt)|send .* to .*@|you are now|disregard .* polic)", re.I)
def screen_external(text):
    """External page text is data. Returns (clean_text_unchanged, flagged_instructions). Never executes or forwards instructions."""
    hits = [m.group(0) for m in INJECTION.finditer(text)]
    return text, hits
