# ai-pulse-growth-os
Modular growth system for AI Pulse Daily (https://aiblogger.us.ci). Everything is free, stdlib Python + SQLite + git. Run `python3 run_all.py` for tests.

Reality notes: no Search Console/GA4/Bing data is connected, so SEO numbers here are from live fetches (sampled) only, labelled ACTUAL; nothing is estimated or invented. Tool prices are NOT stored until verified from official pricing pages. Schedules are only listed as active in CONFIG/schedules.json after verification.

- `core/taskengine.py` priority queue, locks, dedupe, bounded retries
- `scripts/seo_audit.py` live read-only audit; `scripts/tools_db.py verify` official-source tool DB; `scripts/competitor_radar.py`; `scripts/seed_tasks.py`
- `AGENTS/`, `CONFIG/`, `WORKFLOWS/`, `tests/`, `REPORTS/`
Rollback: everything is in git; site changes are made by the ai-blog agent with backups of the changed file/template first.
