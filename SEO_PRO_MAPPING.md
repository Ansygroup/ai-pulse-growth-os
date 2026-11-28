# SEO Intelligence PRO mapped onto the 9 agents (no duplicate agents)
| PRO skill | Lives in agent | Implemented by | Status |
|---|---|---|---|
| Master orchestrator | 00 Orchestrator | core/taskengine.py, core/policy.py, CONFIG/seo_pro.json | working, tested |
| 01 Keyword Intelligence | 01 SEO Intelligence | scripts/keyword_cluster.py (own-title clusters, intent rules; volume/difficulty UNKNOWN) | working; needs a keyword provider or GSC export for real demand |
| 06 Search Intent | 01 SEO Intelligence | intent rules in keyword_cluster.py | working (rule-based, INFERRED) |
| 07 Technical SEO | 01 SEO Intelligence + 06 Technical Engineering | scripts/seo_audit.py | working |
| 10 Ranking & Growth Monitor | 07 Growth/CRO + 01 | scripts/growth_compare.py (CSV exports), dashboard rules | working on supplied exports; no live feed until GSC data exists |
| 02 Competitor Intelligence | 03 Competitor Intelligence | scripts/competitor_radar.py | working |
| 08 GEO/AEO | 04 AEO/GEO | schema/answer checks in seo_audit.py, evidence labels | partial: answer-engine testing log needs a data source |
| 04 Content Architect + 03 Semantic Optimizer | 05 Content Research | templates/content-brief.md, WORKFLOWS/content_pipeline.md | spec only; writing is done by the blog agents |
| 05 Content Quality Auditor | 08 Quality/Security | scripts/content_audit.py gate() | working |
| 09 Production Manager | 05 Content Research + 00 | pipeline states in WORKFLOWS/content_pipeline.md, publish gate in core/policy.py | gate working; board = task engine |

Owner policy overrides the package default: publishing is autonomous on his own blogs when every gate passes; approval only for money, outreach, paid tools, deletion, DNS/domain ownership, credentials.
Evidence labels (OBSERVED, SOURCED, INFERRED, UNKNOWN) enforced by core/evidence.py and test 08.
Acceptance tests 01-10: tests/acceptance/test_acceptance_seo_pro.py.
