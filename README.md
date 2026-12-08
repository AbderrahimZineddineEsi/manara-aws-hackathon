# Dar Al-Oud, Always Open — AWS Cloud Migration

**Team SAM** (Zineddine, Mazen, Shady, Yaseen) · Manara Cloud Computing Hackathon (Al-Madinah)

Cloud migration design, pricing analysis, GenAI tooling, and deployment workspace for migrating the **Dar Al-Oud** Flask + MySQL store from a single back-office PC to AWS without modifying the store's application code.

## Repository Structure

| Path | Contents |
|---|---|
| `HANDOFF.md` | Phase 2 handover: live deployment status, verified metrics, J1–J10 tracker, and Q&A prep guide |
| `dar-al-oud-store/` | Starter Flask + MySQL store (untouched application code, schema, data loader, and 30 product photos) |
| `deploy/` | Live Elastic Beanstalk deployment bundle scripts, `Procfile` (`web`, `notifier`, `adviser`), pinned `requirements.txt`, `.ebextensions/`, `init_db.py`, `translate_products.py`, `load_test.py`, and S3-triggered `lambda/photo_refresh.py` |
| `docs/` | Authoritative architecture & prep docs: [decisions.md](docs/decisions.md), [decision-record.md](docs/decision-record.md), [jury-qa.md](docs/jury-qa.md), [deployment-guide.md](docs/deployment-guide.md), [architecture.drawio](docs/architecture.drawio), [genai-adviser.md](docs/genai-adviser.md), [requirements-tiers.md](docs/requirements-tiers.md), [scaling-explainer.md](docs/scaling-explainer.md) |
| `genai/` | Weekly AI sales adviser system prompt, JSON output schema, offline input builder, and sample dataset output |
| `pricing/` | AWS Pricing Calculator exports (CSV/JSON) and regional cost comparisons (UAE `me-central-1`, Bahrain, US East, Frankfurt DR) |
| `deliverables/phase-1/` | Submitted Phase 1 slide deck PDF, slide HTML/CSS source, video script, and sources/calculations audit |
| `showcase/` | Interactive single-page architecture simulation |
| `brief/` | Official hackathon problem statement, agenda, and submission guide |
| `archive/` | Earlier drafts and superseded Phase 1 reports kept for reference |

## Architecture Summary (Phase 2 Live)

- **Live Store (Sandbox `us-east-1`):** [`https://d3tpjv12mjgmtd.cloudfront.net`](https://d3tpjv12mjgmtd.cloudfront.net) (see [`/product/16`](https://d3tpjv12mjgmtd.cloudfront.net/product/16) for all 8 languages live).
- **Entry, HTTPS & Media:** Amazon CloudFront (`*.cloudfront.net`) routing `/images/*` to a private Amazon S3 bucket via OAC (with an S3-triggered Lambda for automatic cache invalidation) and dynamic pages (caching disabled) to a locked Application Load Balancer protected by CloudFront's managed prefix list, an `X-Origin-Verify` secret header, and a default `403` rule.
- **Application Tier:** AWS Elastic Beanstalk (Python 3.12 AL2023, `v3.1`, 3 `Procfile` processes: `web` with 5 Gunicorn workers, `notifier`, `adviser`) on `t4g.micro` in production (`t3.micro` in sandbox), Auto Scaling min 2 / max 5 across 3 AZs in public subnets (0 NAT Gateways).
- **Database Tier:** Amazon RDS for MySQL `8.4.11` (`db.t4g.micro` production / `db.t3.micro` sandbox, Multi-AZ) in private subnets, encrypted, reachable only from app servers on port 3306, 35-day automated backups, 3 least-privilege MySQL users (`store`, `notifier`, `adviser`), and a PII-free `adviser_orders` view.
- **Security & Operations:** Parameter Store (`SecureString`) for secrets, Systems Manager Session Manager (no SSH / no port 22), least-privilege IAM roles, 5 CloudWatch alarms (including CloudFront `5xxErrorRate >= 75%` for 10 min) + RDS Event Subscription + 4 role-separated SNS topics, and AWS Budgets.
- **GenAI & Responsible AI (Amazon Bedrock):** Weekly Arabic AI sales adviser (`adviser.py`, real starter-data email delivered via SNS) and 7-language product descriptions (`translate_products.py`, **210 descriptions** = **8 languages live** with zero edits to `app.py`), protected by managed **Bedrock Guardrails `v3`** (`dar-al-oud-guardrail`), deterministic Python validation, and human-in-the-loop review (`Amazon Nova Pro` in sandbox; Claude Opus 5.5 or Nova Pro in UAE production).
- **Disaster Recovery & Production Cost:** Production targets UAE (`me-central-1`) with S3 Cross-Region Replication and RDS automated backup replication to Frankfurt (`eu-central-1`, 4-hour rebuild target) at `$106–$119/mo` (`4,763–5,363 SAR/yr` including Khalid's time, >70% under the `$400/mo` cap), with a roadmap to the AWS Saudi Arabia Region once live.
- **Verified Live Benchmarks:**
  - **Failover (stop-a-server):** `19 s` ALB drain (`31 s` Run 1) and `76 s` (`1 min 16 s`) full Auto Scaling replacement, `0` lost orders, cart intact.
  - **Auto Scaling Load Test:** Scaled automatically `2 → 3 → 2` instances; server RAM measured at `394 MiB / 916 MiB` (`0` swap) on `t3.micro`.
  - **PageSpeed Insights:** Desktop `100/100` (`LCP 0.3 s`), Mobile 4G `100/100` (`LCP 1.3 s`), Best Practices `100/100`.
