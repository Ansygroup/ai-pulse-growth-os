# AGENT 05: Content Research and Publishing

**Responsibilities:** Briefs, drafts, refresh; publish only after gates pass; no invented testing claims

**Runtime reality:** existing ai-blog agent owns site writes. Instinct runs a limited number of concurrent agents, so these are specialized modules coordinated by the orchestrator through the shared SQLite task engine, not eight always-on processes.

**Inputs:** tasks of its agent id from `DATABASE/growth_os.sqlite`; shared JSON under `DATABASE/`.
**Outputs:** JSON under `DATABASE/`, Markdown under `REPORTS/`, rows in `action_log`.
**Rules:** no fabricated data, prices, citations, ratings or testing claims; hold a resource lock before changing anything; reversible changes only; escalate after 3 failed retries.
**Acceptance:** its tests in `tests/` pass and evidence is recorded on the task.

**Absorbed SEO Intelligence PRO skills:** AI Content Architect, Semantic Content Optimizer, Content Production Manager pipeline. See docs/SEO_PRO_MAPPING.md. Evidence labels required on every finding.
