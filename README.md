# Dar Al-Oud, Always Open — AWS Cloud Migration

**Team SAM** (Zineddine, Mazen, Shady, Yaseen) · Manara Cloud Computing Hackathon (Al-Madinah)

Cloud migration design, pricing analysis, GenAI tooling, and deployment workspace for migrating the **Dar Al-Oud** Flask + MySQL store from a single back-office PC to AWS without modifying the store's application code.

## Repository Structure

| Path | Contents |
|---|---|
| `dar-al-oud-store/` | Starter Flask + MySQL store (untouched application code, schema, data loader, and 30 product photos) |
| `docs/` | Authoritative architecture docs: [decisions.md](docs/decisions.md), [decision-record.md](docs/decision-record.md), [architecture.drawio](docs/architecture.drawio), [genai-adviser.md](docs/genai-adviser.md), [requirements-tiers.md](docs/requirements-tiers.md), [scaling-explainer.md](docs/scaling-explainer.md) |
| `genai/` | Weekly AI sales adviser system prompt, JSON output schema, offline input builder, and sample dataset output |
| `pricing/` | AWS Pricing Calculator exports (CSV/JSON) and regional cost comparisons (UAE `me-central-1`, Bahrain, US East, Frankfurt DR) |
| `deliverables/phase-1/` | Submitted Phase 1 slide deck PDF, slide HTML/CSS source, video script, and sources/calculations audit |
| `showcase/` | Interactive single-page architecture simulation |
| `brief/` | Official hackathon problem statement, agenda, and submission guide |
| `archive/` | Earlier drafts and superseded Phase 1 reports kept for reference |

## Architecture Summary

- **Entry & HTTPS:** Amazon CloudFront (`*.cloudfront.net`) routing `/images/*` to Amazon S3 and dynamic pages (caching disabled) to an Application Load Balancer protected by CloudFront's managed prefix list and a secret header.
- **Application Tier:** AWS Elastic Beanstalk (Python, Gunicorn via `Procfile`) on `t4g.micro` (`t3.micro` fallback), Auto Scaling min 2 / max 5 across 3 AZs in public subnets (avoiding NAT Gateway cost).
- **Database Tier:** Amazon RDS for MySQL (`db.t4g.micro`, Multi-AZ) in private subnets, reachable only from app servers on port 3306, with 35-day automated backups.
- **Security & Operations:** Parameter Store (`SecureString`) for secrets, Systems Manager Session Manager (no SSH / no port 22), least-privilege IAM roles and DB users, CloudWatch + SNS alarms, AWS Budgets, and S3-triggered Lambda for CloudFront photo invalidation.
- **Disaster Recovery:** S3 Cross-Region Replication and RDS automated backup replication to Frankfurt (`eu-central-1`), with a 4-hour rebuild target.
- **GenAI (Amazon Bedrock):** Weekly Arabic AI sales adviser (Claude Opus 5.5 via Bedrock, read-only aggregated SQL view, human-in-the-loop) plus multilingual product descriptions (Phase 2).
