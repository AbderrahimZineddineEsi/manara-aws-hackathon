# Dar Al-Oud Store Cloud Migration — AI Summary

| Field | Value |
| :--- | :--- |
| **True / Brand Name** | Dar Al-Oud Store Cloud Migration (Manara Cloud Computing Hackathon — AlMadinah Track) |
| **Folder Path** | `/home/zeno/Documents/work/Competitions/manara_hackathon` |
| **GitHub Repo** | None at root (`manara_hackathon` is not a git repo). Starter app inside `dar-al-oud-store/` originates from `https://github.com/AymanMahmoud33/dar-al-oud-store.git` (branch `main`, commit `2026-11-28`: *"Dar Al-Oud starter repo"*). |
| **Classification** | **Ongoing** (Active Competition Phase 1) |
| **Status Rationale** | Architecture & ADR docs in `docs/` were actively authored Nov 29–30, 2026 ahead of the Phase 1 submission deadline (**December 4, 2026, 11:59 PM Saudi Time**). `docs/design-decisions-checklist.md` has 5/5 core service discussions completed and ~18 technical items still open (`[ ]`), before producing the 10-slide deck, <=5-min pitch video, and Phase 2 (~6h) live AWS build. |

---

## 1. Executive Summary & Problem Statement
Competition entry for the **Manara Cloud Computing Hackathon (AlMadinah Track)**. The scenario tasks participants with migrating **Dar Al-Oud**, a family-owned Madinah store selling oud, perfumes, and dates to pilgrims and repeat international buyers (Indonesia, Egypt, Turkey), off a single back-office desktop PC (Flask + MySQL 8 + local disk images + weekly USB `mysqldump`) onto AWS—without rewriting the application code.

During the previous Ramadan, a 2-day local power outage caused an estimated **SAR 18,000** in lost sales (~SAR 375/hour on peak nights). The design goal is multi-AZ high availability, auto-scaling for 10x Ramadan spikes, HTTPS, fast global image delivery, automated backups, security, and a clear FinOps business case for non-technical stakeholders (Abu Khalid & Khalid).

---

## 2. Architecture & Folder Contents
- `AlMadinah Problem Statement_ Dar Al-Oud Store Cloud Migration.pdf` — Problem brief (Arabic).
- `_المدينة - دليل التقديم لهاكاثون الذكاء الاصطناعي .pdf` — Phase 1 submission & pitch deck guide.
- `dar-al-oud-store/` (41 MB, starter Flask app — kept unmodified per hackathon rules):
  - `app.py` (294 lines): Flask routes (`/`, `/product/<id>`, `/lang/<code>`, `/cart`, `/checkout`, `/order/<id>`, `/admin/orders`, `/health`, `/images/<file>`). Supports `DB_SSL_CA`, `IMAGE_BASE_URL` vs `IMAGE_DIR`, transactional stock decrement, and graceful HTTP 503 on DB `OperationalError`.
  - `store.sql` (17 KB): MySQL 8 InnoDB `utf8mb4` dump (4 tables: `products`, `orders`, `order_items`, `product_descriptions`; 30 products; 60 past orders).
  - `load_data.py`, `docker-compose.yml` (`mysql:8.0`), `images/` (30 JPEG product photos, 600x600, ~600 KB total), `templates/` (8 Jinja templates), `static/style.css`, `requirements.txt`.
- `docs/` (user-authored cloud architecture & decision engineering):
  - `aws-services.md`: Maps allowed vs. blocked AWS services against 10 problem requirements.
  - `requirements-tiers.md`: Must-have (25+30+15+15 pts), Should-have, and Stretch scoring tiers (10 pts).
  - `design-decisions-checklist.md`: Comprehensive checklist across Resilience, Sizing/Scaling, Network, App Deployment, Data, Migration, Cost, and Operations.
  - `decisions.md` (270 lines): Formal Architecture Decision Records (ADRs) with business-first rationale and rejected alternatives:
    1. **App Hosting:** AWS Elastic Beanstalk (Python + Gunicorn across 2+ AZs) over raw EC2+ASG, Lightsail, or Lambda.
    2. **Media Delivery:** Amazon S3 + CloudFront via `IMAGE_BASE_URL` env var (over EFS/EBS).
    3. **DB Migration:** One-off dump & load (`mysqldump` / `load_data.py`) over AWS DMS (16 KB DB size, homogeneous MySQL 8 engine, zero DMS collision risk; ~5–15 min cutover freeze = ~SAR 30–95 peak impact).
    4. **HTTPS & Routing:** CloudFront in front of ALB (`*.cloudfront.net` built-in TLS, `/images/*` -> S3, default -> ALB with `CachingDisabled` + custom secret header) because ACM and Route 53 are disallowed in the hackathon sandbox.
    5. **Pricing Strategy (Provisional):** On-Demand for 1–3 months, then 1-year Compute Savings Plan + Database Savings Plan / RDS Reserved Instance.

---

## 3. Tech Stack, Constraints & AWS Services
- **Application Stack:** Python >=3.10, Flask `3.1.3`, PyMySQL `1.2.4`, Gunicorn `27.0.1`, cryptography `50.0.1`, MySQL 8.0.
- **Target Allowed AWS Stack:** Elastic Beanstalk, EC2 + Auto Scaling, VPC (2+ AZs, public/private subnets, Security Groups), ALB, CloudFront, S3, Amazon RDS for MySQL (Multi-AZ), IAM Roles, AWS Systems Manager (Session Manager + Parameter Store SecureString), CloudWatch, SNS, Pricing Calculator, AWS Budgets, Cost Explorer; optional stretch: Lambda + Amazon Bedrock (populating `product_descriptions`).
- **Disallowed AWS Services (Design Constraints):** Route 53, ACM, Secrets Manager, SES, CloudFormation/CDK, API Gateway, DynamoDB.

---

## 4. Future Work / Remaining Tasks
1. Finalize ~18 open checklist items in `docs/design-decisions-checklist.md` (exact AZ count, instance types, ASG thresholds, NAT/VPC subnetting, backup retention, DR plan).
2. Run AWS Pricing Calculator (On-Demand vs. 1-year Savings Plans / RDS RI).
3. Draw architecture diagram and produce the 10-slide presentation deck + <=5-min pitch video before **Dec 4, 2026**, followed by Phase 2 live AWS build (~6 hours).

---

## 5. CV / Resume Highlights (Use once Phase 1/2 concludes or frame as in-progress cloud architecture)
- Authored formal Architecture Decision Records (ADRs) for a zero-code-change, Multi-AZ AWS cloud migration (Elastic Beanstalk, RDS MySQL Multi-AZ, S3 + CloudFront edge TLS/routing, SSM Parameter Store) designed to handle 10x seasonal traffic spikes under strict IAM/service constraints (no ACM, Route 53, or IaC).
