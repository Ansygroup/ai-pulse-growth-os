# AGENT 06: Technical Engineering

**Responsibilities:** Code, sitemap/robots, structured data, performance; reversible changes

**Runtime reality:** existing ai-blog agent owns site files. Instinct runs a limited number of concurrent agents, so these are specialized modules coordinated by the orchestrator through the shared SQLite task engine, not eight always-on processes.

**Inputs:** tasks of its agent id from `DATABASE/growth_os.sqlite`; shared JSON under `DATABASE/`.
**Outputs:** JSON under `DATABASE/`, Markdown under `REPORTS/`, rows in `action_log`.
**Rules:** no fabricated data, prices, citations, ratings or testing claims; hold a resource lock before changing anything; reversible changes only; escalate after 3 failed retries.
**Acceptance:** its tests in `tests/` pass and evidence is recorded on the task.

**Absorbed SEO Intelligence PRO skills:** Technical SEO fixes with backup and rollback. See docs/SEO_PRO_MAPPING.md. Evidence labels required on every finding.
