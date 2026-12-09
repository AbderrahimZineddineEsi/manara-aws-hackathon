# Dar Al-Oud, Always Open — AWS Cloud Migration

**Team SAM** (Zineddine, Mazen, Shady, Yaseen) · Manara Cloud Computing Hackathon (Al-Madinah)

Cloud migration design, pricing analysis, GenAI tooling, and live AWS deployment migrating the **Dar Al-Oud** (`دار العود`) Flask + MySQL store from a single back-office PC to AWS without modifying a single line of the starter store's application code.

- **Official Public Juries Repository:** [`https://github.com/AbderrahimZineddineEsi/aws-manarah-hackathon-official`](https://github.com/AbderrahimZineddineEsi/aws-manarah-hackathon-official)
- **Live Store (Sandbox `us-east-1`):** [`https://d3tpjv12mjgmtd.cloudfront.net`](https://d3tpjv12mjgmtd.cloudfront.net) (see [`/product/16`](https://d3tpjv12mjgmtd.cloudfront.net/product/16) for all **8 languages** live)
- **AWS UAE Pricing Calculator Estimate:** [`https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35`](https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35)
- **Private Team Workspace Repo:** `https://github.com/AbderrahimZineddineEsi/manara-aws-hackathon`

---

## Phase 2 Judging Deliverables

| Deliverable | Path |
|---|---|
| **5-Slide Final Pitch Deck `v2` (PDF — Abu Khalid Edition)** | [Dar-Al-Oud_Always-Open_Phase2_deck_v2.pdf](deliverables/phase-2/Dar-Al-Oud_Always-Open_Phase2_deck_v2.pdf) *(original v1 kept at [Dar-Al-Oud_Always-Open_Phase2_deck.pdf](deliverables/phase-2/Dar-Al-Oud_Always-Open_Phase2_deck.pdf))* |
| **Slide-by-Slide Presenter Guide for Deck `v2` (EN / AR)** | [slide-by-slide-guide-v2.md](deliverables/phase-2/slide-by-slide-guide-v2.md) · [slide-by-slide-guide-v2-ar.md](deliverables/phase-2/slide-by-slide-guide-v2-ar.md) |
| **Business Case & Pricing Report (4-Page PDF / HTML)** | [business-case.pdf](deliverables/phase-2/business-case.pdf) · [business-case.html](deliverables/phase-2/business-case.html) · [stage1-artifact-notes.md](pricing/stage1-artifact-notes.md) |
| **Architecture Decision Record + 16 Live Evidences (8-Page PDF / MD)** | [decision-record.pdf](deliverables/phase-2/decision-record.pdf) · [decision-record.html](deliverables/phase-2/decision-record.html) · [decision-record.md](docs/decision-record.md) |
| **Live Verification & Scenarios Dossier (6-Page PDF / HTML / MD)** | [live-verification-and-scenarios.pdf](deliverables/phase-2/live-verification-and-scenarios.pdf) · [live-verification-and-scenarios.html](deliverables/phase-2/live-verification-and-scenarios.html) · [live-verification-and-scenarios.md](deliverables/phase-2/live-verification-and-scenarios.md) |
| **Architecture Diagram (PNG / PDF / Draw.io)** | [architecture.png](deliverables/phase-2/architecture.png) · [architecture.pdf](deliverables/phase-2/architecture.pdf) · [architecture.drawio](docs/architecture.drawio) |
| **Stage Pitch Pack (`pitch/` — quick access for presenters)** | [pitch/](pitch/) (`v2` deck, calibrated 4:15–4:45 Arabic script, and bilingual interactive Q&A HTML) |
| **4-Minute Calibrated Arabic Script (`Deck v2`)** | [demo-script-4min-v2-ar.md](deliverables/phase-2/demo-script-4min-v2-ar.md) *(earlier 6-min drafts kept at [demo-script-6min.md](deliverables/phase-2/demo-script-6min.md) · [demo-script-6min-ar.md](deliverables/phase-2/demo-script-6min-ar.md))* |
| **Interactive Bilingual Jury Q&A Catalog (HTML — EN / AR)** | [jury-qa-catalog.html](deliverables/phase-2/jury-qa-catalog.html) *(original Markdown Q&As kept at [jury-qa.md](docs/jury-qa.md) · [jury-qa-ar.md](docs/jury-qa-ar.md))* |
| **DR, Cutover & Cleanup Runbook** | [dr-runbook.md](docs/dr-runbook.md) |

---

## Repository Structure

| Path | Contents |
|---|---|
| `HANDOFF.md` | Phase 2 handover: official repo links, deliverables table, verified live metrics, J1–J10 tracker, pre-judging checklist, and AI prep guide |
| `deliverables/phase-2/` | Final Phase 2 deck PDF + HTML source, 6-minute EN/AR live demo scripts, 44-screenshot verification log, architecture PNG/PDF, and decision record PDF |
| `dar-al-oud-store/` | Starter Flask + MySQL store (untouched application code, schema, data loader, and 30 product photos) |
| `deploy/` | Live Elastic Beanstalk deployment bundle scripts, `Procfile` (`web`, `notifier`, `adviser`), pinned `requirements.txt`, `.ebextensions/`, `init_db.py`, `translate_products.py`, `load_test.py`, and S3-triggered `lambda/photo_refresh.py` |
| `docs/` | Authoritative architecture & prep docs: [decisions.md](docs/decisions.md), [decision-record.md](docs/decision-record.md), [jury-qa.md](docs/jury-qa.md), [jury-qa-ar.md](docs/jury-qa-ar.md), [dr-runbook.md](docs/dr-runbook.md), [deployment-guide.md](docs/deployment-guide.md), [architecture.drawio](docs/architecture.drawio), [genai-adviser.md](docs/genai-adviser.md), [requirements-tiers.md](docs/requirements-tiers.md), [scaling-explainer.md](docs/scaling-explainer.md) |
| `genai/` | Weekly AI sales adviser system prompt, JSON output schema, offline input builder, and sample dataset output |
| `pricing/` | AWS Pricing Calculator exports (CSV/JSON), [stage1-artifact-notes.md](pricing/stage1-artifact-notes.md), and regional cost comparisons (UAE `me-central-1`, Bahrain, US East, Frankfurt DR) |
| `deliverables/phase-1/` | Submitted Phase 1 slide deck PDF, slide HTML/CSS source, video script, and sources/calculations audit |
| `showcase/` | Interactive single-page architecture simulation |
| `brief/` | Official hackathon problem statement, agenda, and submission guide |
| `archive/` | Earlier drafts and superseded Phase 1 reports kept for reference |

---

## Architecture Summary (Phase 2 Live)

- **Entry, HTTPS & Media:** Amazon CloudFront (`*.cloudfront.net`) routing `/images/*` to a private Amazon S3 bucket via OAC (with an S3-triggered Lambda for automatic cache invalidation) and dynamic pages (caching disabled) to a locked Application Load Balancer protected by CloudFront's managed prefix list, an `X-Origin-Verify` secret header, and a default `403` rule.
- **Application Tier:** AWS Elastic Beanstalk (Python 3.12 AL2023, `v3.1`, 3 `Procfile` processes: `web` with 5 Gunicorn workers, `notifier`, `adviser`) on `t4g.micro` in production (`t3.micro` in sandbox), Auto Scaling min 2 / max 5 across 3 AZs in public subnets (`0` NAT Gateways).
- **Database Tier:** Amazon RDS for MySQL `8.4.11` (`db.t4g.micro` production / `db.t3.micro` sandbox, Multi-AZ) in private subnets, encrypted, reachable only from app servers on port 3306, 35-day automated backups, 3 least-privilege MySQL users (`store`, `notifier`, `adviser`), and a PII-free `adviser_orders` view.
- **Security & Operations:** Parameter Store (`SecureString`) for secrets, Systems Manager Session Manager (no SSH / no port 22), least-privilege IAM roles, 5 CloudWatch alarms (including CloudFront `5xxErrorRate >= 75%` for 10 min) + RDS Event Subscription + 4 role-separated SNS topics, and AWS Budgets.
- **GenAI & Responsible AI (Amazon Bedrock):** Weekly Arabic AI sales adviser (`adviser.py`, real starter-data email delivered via SNS) and 7-language product descriptions (`translate_products.py`, **210 descriptions** = **8 languages live** with zero edits to `app.py`), protected by managed **Bedrock Guardrails `v3`** (`dar-al-oud-guardrail`), deterministic Python validation, and human-in-the-loop review (`Amazon Nova Pro` in sandbox; Claude Opus 5.5 or Nova Pro in UAE production).
- **Disaster Recovery & Production Cost:** Production targets UAE (`me-central-1`) with S3 Cross-Region Replication and RDS automated backup replication to Frankfurt (`eu-central-1`, 4-hour rebuild target) at **`$106–$119/mo`** (**`4,763–5,363 SAR/yr`** including Khalid's 1–2 h/mo — `33–40%` below today's `7,980 SAR/yr` PC cost and `>70%` under the `$400/mo` cap), with a roadmap to the AWS Saudi Arabia Region once live.

---

## Verified Live Benchmarks

- **PageSpeed Insights (`< 2.5 s` target proven):**
  - Desktop: **`100/100`** (`LCP 0.3 s`), Best Practices `100/100`.
  - Mobile Slow 4G: **`100/100`** (**`LCP 1.0 s`**, `FCP 0.9 s`, `TBT 0 ms`, `CLS 0`), Best Practices `100/100` ([live report](https://pagespeed.web.dev/analysis/https-d3tpjv12mjgmtd-cloudfront-net/wy4fof14q8fvw2n3o9h6v5?form_factor=mobile)).
- **Auto Scaling Load Test (`2 → 3 → 2`):** **`53,137` requests in `285.5 s`** (`186.1 req/s`, **`0` errors = `0.00%`**), CPU `0.79% → 93.41%`, full `2 → 3 → 2` cycle in **`7 min 33 s`**.
- **Stop-a-Server Failure Test (`0` lost orders proven):** Run 2 achieved `19 s` ALB drain and `76 s` (`1 min 16 s`) EC2 replacement; Run 3 (documented in [live-verification-and-scenarios.md](deliverables/phase-2/live-verification-and-scenarios.md)) achieved `~22 s` ALB drain, **`83/83` consecutive `HTTP 200`** on the surviving server, **Order `#69` (`SAR 450`)** placed while the server was down (`0` lost orders, cart intact), and full 2-server recovery in **`2 min 27 s`**.
- **Live Server RAM (`t3.micro`):** Web-only baseline `394 / 916 MiB`; with all 3 `Procfile` processes (`web` + `notifier` + `adviser`) running: **`465 / 916 MiB` used** (`303 MiB` available, `0` swap) — empirically proving a `512 MiB` `t4g.nano` would OOM-kill.
- **MySQL Hard PII Isolation:** `adviser` user reads `adviser_orders` cleanly and receives MySQL error **`1142: SELECT command denied to user 'adviser' for table 'orders'`**.
