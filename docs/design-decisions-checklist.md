# Design decisions that aren't "which service"

A checklist to work through one by one. Nothing here is decided yet. Tick a box and write the decision and the reason next to it once settled.

Format: `- [ ] Question` then `Decision:` and `Why:` lines to fill in.

## Resilience

- [x] How many AZs to use (2 or 3)?
  Decision: subnets in 3 AZs · Why: subnets are free and give Auto Scaling more places to replace servers; per-AZ paid parts (minimum servers, NAT) are decided separately (see `decisions.md` §6)
- [x] Single-AZ or Multi-AZ for the database?
  Decision: Multi-AZ DB instance (one standby) · Why: automatic failover after a short pause, no confirmed order lost, no one has to act at night (see `decisions.md` §7)
- [x] Minimum and maximum number of app servers?
  (Min = fewest ever running, so one can fail. Max = hard cap that limits the bill during a bug or attack.)
  Decision: **min 2, max 5** (max confirmed 2026-12-03: worst case $110.54/month priced) · Why: 2 meets "survive one failure"; a 3rd adds no needed capacity and can't survive what the database can't (see `decisions.md` §8)
- [x] Plan for a whole-Region failure (stretch goal)? Target recovery time?
  Decision: **B, data copies in a 2nd Region** (replicated RDS backups + S3 replication); Khalid rebuilds from a tested guide, practised yearly; C shown as an upgrade · **Target: 4 h, minutes of orders** (notice 15 min + wait 1 h + rebuild 1–2 h); free parts pre-built in Frankfurt (see `decisions.md` §27.3) · Why: protects the data in the worst case for ~$1–3/month; C costs more per year than the downtime it saves (see `decisions.md` §9)

## Sizing and scaling

- [x] Instance size for the app and for the database (only small sizes allowed)?
  Decision: **app t4g.micro, DB db.t4g.micro** (t3 same size as fallback) · Why: measured ~104 MB app memory and ~2 ms CPU/request; peak is ~40× below the micro baseline; t4g is cheaper and the t3 fallback is a one-setting change (see `decisions.md` §10)
- [x] What triggers scaling (CPU, request count), and how fast to scale up and back down?
  Decision: **average CPU; up > ~10% for 5 min (+1), down < ~4% for 5 min (−1), cooldown 360 s** (provisional) · Why: CPU is what runs out; 10% is the t4g baseline where burst charges start, and an extra server is cheaper than bursting; late scale-up loses sales, late scale-down costs cents · **⚠ REVISIT: details (bursting, thresholds, flapping) not yet understood** (see `decisions.md` §14)
- [x] Scheduled extra capacity for Ramadan in advance, or react to load only?
  Decision: **react only** (CPU rule, min 2 / max 5) · Why: the 2 always-on servers already exceed the estimated peak; a schedule would need re-dating every year (silent failure if forgotten); the ramp is gradual and spread across time zones, so a ~10-min lag is harmless (see `decisions.md` §15)

## Network

- [x] Subnet layout: what is public, what is private?
  Decision: **load balancer + app servers in public subnets (security group: load balancer only), RDS in private subnets**, in all 3 AZs · Why: every way out for private servers either doubles the bill (NAT gateways) or adds upkeep and a failure point (NAT instance, endpoints) for a narrow gain (only matters if a Beanstalk-managed security group is changed by mistake); servers hold no data · Residual risk stated (see `decisions.md` §16)
- [x] Security group rules: who may talk to whom, on which ports?
  Decision: **LB ← CloudFront managed address list + secret header (port 80); app ← LB only (port 80, no 22); DB ← app only (3306); outbound default; humans reach the DB only via Session Manager on an app server** · Why: non-CloudFront traffic dropped before the LB (not billed); header blocks other people's CloudFront; restricting outbound gains ~nothing since 443-anywhere is needed; a temporary public DB would break §16 and must-have #6 (see `decisions.md` §17)
- [x] How do servers in private subnets reach the internet (if they need to), and what does it cost?
  Decision: **not needed**: app servers are public and use the internet gateway (no extra cost); the DB needs no way out · Why: follows from the subnet layout (see `decisions.md` §16)

## App deployment

- [x] How is the app installed on a server: startup script, pre-built server image, or package?
  Decision: **plain Beanstalk source bundle; every package pinned (incl. indirect) via `pip freeze`** · Why: no manual per-deploy step for Khalid; same versions on every server; only residual risk is a rare PyPI outage at launch. Custom image rejected: brings back OS patching, one image per processor, DR copy (see `decisions.md` §18)
- [x] How does the app run on the server: development server or gunicorn, and how many workers?
  Decision: **gunicorn via a Procfile, 5 workers, 1 thread each** · Why: same command as the README with no hidden Beanstalk defaults; 5 = gunicorn's (2×cores)+1, checked to fit memory (~190 MB) and DB connections (25 of ~60); idle workers are free (see `decisions.md` §13)
- [x] Where are `SECRET_KEY` and the database password stored, and how do servers receive them? (`SECRET_KEY` must be identical on every server.)
  Decision: **`SECRET_KEY`, DB password and `ADMIN_PASSWORD` in Parameter Store SecureString, referenced by Beanstalk environment secrets (fetched at server start); non-secret settings as plain properties** · Why: Khalid isn't security-trained, so remove accidental leak paths (settings page, screenshots, saved configs, zips, git); a separate permission for reading secrets · Watch: misconfiguration fails silently, check after first deploy (see `decisions.md` §19)
- [x] What does the load balancer's health check test? (`/health` only checks the app process, not the database. A deeper check can mark every server unhealthy at once if the database has a problem.)
  Decision: **shallow `/health`; DB problems and DB-unreachable servers covered by CloudWatch alarms** · Why: never turns a DB outage (any time, e.g. a Ramadan night) into mass replacement and a longer outage; deep's gain is small (one-server DB failures mostly happen at deploys, when someone watches, and replacement doesn't fix a shared cause) · **Requires: a 5xx-error alarm** (Operations) (see `decisions.md` §20)

## Data

- [x] Backup retention: how many days to keep?
  Decision: **35 days** (RDS maximum) · Why: covers the longest gap between a mistake and its discovery: international shipping (2–4 weeks) + customer complaint; cost ~nothing (see `decisions.md` §21)
- [x] How are photos stored and named, and what cache settings apply?
  Decision: **same names (SKU.jpg) in S3 `images/`; CloudFront cache 1 year, browsers 1 hour; S3 upload triggers a Lambda that invalidates the photo; Lambda-error alarm required** · Why: long cache serves should-have #4 abroad; no manual step for Khalid; changes visible in minutes (new visitors) / ≤1 h (returning); costs ~nothing (see `decisions.md` §22)
- [x] How are the 30 products and 60 orders loaded, and in what order relative to the cutover?
  Decision: **rehearsal load days before (then reloaded); final `mysqldump` → RDS via Session Manager after the office store is stopped, verified before the switch** · Why: no order can land on the old side; rehearsal removes most day-of risk (see `decisions.md` §23)

## Migration

- [x] Which of the 7 Rs do we follow? (Realistic options: Rehost or Replatform. Refactor is ruled out because the store can't be rewritten.)
  Decision: **Replatform** *(written by agy)* · Why: zero lines of `app.py` change (we only configure existing env vars), while moving hosting, MySQL, and photos to managed AWS services (Beanstalk, Multi-AZ RDS, S3 + CloudFront) removes recurring OS/DB/failover maintenance for Khalid (see `decisions.md` §10)
- [x] Cutover sequence: what are the ordered steps around the switch, so no orders are lost?
  Decision: **stop store + "we're moving" page → dump → load → verify counts/pages → switch address → keep page until old TTL expires; office DB kept as rollback copy** · Why: one side takes orders at a time; rollback rule before/after the switch (see `decisions.md` §23; sequence to review)
- [x] Acceptable downtime during cutover: hours, minutes, or near zero?
  Decision: **minutes (~5–15), off-season, office PC shows a static "we're moving" page** · Why: ≈ SAR 30–95 at peak rate at most; near zero needs a proxy for little gain; rehearsal replaces the need for an hours-long window (see `decisions.md` §23)

## Cost

- [x] On-Demand, Savings Plan, or a mix for the always-on part?
  Decision: **On-Demand for 1–3 months (through Ramadan), then commit to the measured size** · Why: costs at most SAR 109; avoids locking ~SAR 1,166/year into a guessed size; may reveal a smaller size (nano) (see `decisions.md` §27.2)
- [x] Which items to include in the comparison (internet line, Khalid's time, downtime cost)?
  Decision: **PC + electricity = savings; internet line left out of both sides; Khalid's time 10 h → ~1–2 h/month (provisional); downtime shown as a risk priced at SAR 375/h, not as a saving** · Why: honest numbers a judge can't knock down (see `decisions.md` §25)
- [x] Spending limit for the alert?
  Decision: **monthly budget, alerts at forecast > $104, actual > $104, actual > $128 (UAE)** (+ server count > 2 alarm to Khalid) · Why: $90 ≈ normal bill + one extra server all month; $111 = beyond our own worst case; a budget can't catch short scaling, so a server-count alarm does (see `decisions.md` §27.4; UAE amounts in §27.8)

## Operations

- [x] Which alerts fire, and who gets them?
  Decision: **SNS email. Both Khalid + Abu Khalid: store down (healthy servers = 0), spending limit. Khalid only: Beanstalk health, 5xx, DB events, photo-Lambda errors** · Why: store-down only when nothing automatic can fix it; Abu Khalid as backup (calls Khalid's named trusted person); Beanstalk health turns red on deploys, so not to the owner; spending is the owner's business and may signal an attack (see `decisions.md` §24)
- [x] How do we access servers without SSH?
  Decision: **Logs-first workflow + Systems Manager Session Manager enabled for break-glass / build-day inspection and one-off VPC tasks** *(written by agy)* · Why: port 22 stays closed with no SSH keys (Must-have #6), avoids config drift from hand-patching scaling servers, and keeps an IAM-gated terminal escape hatch for build day and private-RDS tasks · **Revisit note:** Session Manager requires outbound HTTPS (port 443) to AWS SSM — revisit once the private-subnet / NAT decision is made (see `decisions.md` §11)
- [x] How does Abu Khalid get an email for every new order (stretch #4)?
  Decision: **order notifier as a second process on the app servers (Procfile), emailing through SNS; it records each emailed order in a table (`notified_orders`) and sends any order not in it; $0** · Why: the whole order on his phone within a minute; no missed order whatever order checkouts finish in (a "last order number" marker can skip one); runs where the database and the internet are already reachable; a crash can't stop the store (see `decisions.md` §28)

- [x] GenAI bonus: which feature, and which model?
  Decision: **weekly AI sales adviser email**: every Saturday 08:00, a process on the app servers sends the week's sales totals to **Claude Opus 5.5 on Amazon Bedrock** and emails Abu Khalid up to 5 actions in Arabic (restock, packs, discounts, follow-up) through SNS; it only suggests · Why: weekly business value for the owner, $0 infrastructure and about SAR 25 a year, no customer details leave the database, no store code change; a timed Lambda needs EventBridge (blocked) (see `decisions.md` §30, `docs/genai-adviser.md`)

## Service discussions (from the service shortlist)

- [x] App: EC2 + Auto Scaling, or Elastic Beanstalk? → **Elastic Beanstalk** (see `decisions.md` §1)
- [x] Photos: S3 or EFS, and add CloudFront or not? → **S3 + CloudFront** (see `decisions.md` §2)
- [x] Database move: DMS, or `load_data.py` / mysqldump? → **One-off dump and load** (see `decisions.md` §3)
- [x] HTTPS and entry point: ELB alone, or CloudFront in front (ACM isn't available)? → **CloudFront in front of the load balancer** (see `decisions.md` §4)
- [x] Pricing options for the always-on part: On-Demand vs 1-year Savings Plan? → **Start On-Demand, commit after 1–3 months** (provisional until calculator numbers; see `decisions.md` §5)

## Open discussion notes *(written by agy)*

- **GenAI bonus: decided 2026-12-04**, see the ticked item under Operations and `decisions.md` §30. *(Earlier note:)* **AI log-summarizer idea:** On-demand `Lambda` + `CloudWatch Logs` + `Amazon Bedrock` to summarize logs when Khalid debugs, vs. Bedrock product descriptions in customers' languages (Stretch Goal #5). Not yet decided; see `decisions.md` §12.
- **Pricing Calculator done (2026-12-03, `decisions.md` §26):** $79.27/month On-Demand (us-east-1); DR B $0.52, DR C $14.03; worst case $110.54.

## What's left (deadline 4 Dec 2026, 11:59 PM Saudi time)

1. **Quick confirms:** Budgets spending limit; max 5 servers; mark §5 final.
2. **Design gaps** (decide which to design vs list as "next steps"): GenAI feature; §14 scaling at 10x; §9 recovery-time target; alert gaps (DB-only outage, whole-Region failure).
3. **Slide content:** team name + tagline, persona + journey map, Vision 2030, KPIs + adoption path, next steps.
4. **Deliverables:** architecture diagram, 10 slides, video (≤5 min); refresh the design report (§11 still says AWS bill TBD).
- **Operations requirements:** a 5xx-error alarm and a DB-state alarm (§20), and a Lambda-error alarm for photo invalidation (§22).
- **⚠ Revisit before slides:** §14 scaling-trigger details (bursting, thresholds, flapping).
- **Housekeeping:** `decisions.md` has two sections numbered §10 (7 Rs and instance sizes).
