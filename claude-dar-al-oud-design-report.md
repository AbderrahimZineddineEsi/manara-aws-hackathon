# Dar Al-Oud Store Cloud Migration: full design report

State of the work as of 2 December 2026. This report is self-contained. It covers the challenge, the existing application, the proposed AWS design, every decision and rejected alternative, behaviour under failure, scaling, security, cost, migration, requirement coverage and everything still open.

## 0. How to read this report

- **Nothing is deployed.** This is a design. The only measurement taken is a local run of the app (section 6).
- **Order of authority when sources disagree:** (1) the official problem statement (Appendix B), (2) the decisions log (Appendix A), with later sections overriding earlier ones, (3) the summaries in sections 1 to 16.
- **Confidence labels used:** *verified* (checked against AWS documentation, as recorded in the log), *measured* (local run), *estimate* or *model* (the team's own reasoning), *provisional* (chosen but to be confirmed), *open* (not decided).
- Dollar figures are rough, mostly not confirmed for the target Region, and must be replaced by AWS Pricing Calculator output.
- "§n" refers to a section of the decisions log in Appendix A. The log has two sections numbered §10; they appear here as "§10 (7 Rs)" and "§10 (sizes)".

## 1. The challenge

### 1.1 Context

Manara Cloud Computing Hackathon, Dar Al-Oud Store Cloud Migration. Dar Al-Oud is a fictional family shop near Al-Masjid an-Nabawi in Madinah selling oud, perfume and dates. Visitors buy in the shop, then order online after flying home. The whole online store (app, database, photos) runs on one desktop PC in the back office. Last Ramadan a power cut took it offline for two days on the busiest nights, losing about SAR 18,000 in sales. The owner wants to move to the cloud before next season but must be convinced it is worth the money.

| Persona | Situation | Needs |
|---|---|---|
| Abu Khalid, 52, owner | Not technical, decides on cost and risk | Yearly AWS cost against today, and the risk removed |
| Khalid, 24, nephew | Computer science student, maintains the PC part-time | A setup he can run without staying up at night, with automatic backups |
| Customers abroad | Pilgrims back in Indonesia, Egypt, Turkey and elsewhere | A store that is always up and loads quickly, especially in Ramadan and Hajj |

### 1.2 Today's figures (fictional, from the brief)

| Item | Today |
|---|---|
| Server | One desktop PC running app, database and photos |
| PC cost | SAR 4,500, replaced every 3 years |
| Internet line | SAR 350 per month |
| PC electricity (24/7) | About SAR 40 per month |
| Khalid's maintenance | About 10 hours per month at SAR 50 per hour |
| Backups | Copied to USB weekly, when Khalid remembers |
| Normal traffic | About 300 visitors per day |
| Peak traffic | About 3,000 visitors per day in the last 10 nights of Ramadan |
| Last outage | 2 days in Ramadan, about SAR 18,000 lost sales |

### 1.3 Phases and deadline

- **Phase 1 (current):** online. A 10-slide deck (PDF or PPT) and a pitch video of at most 5 minutes (strictly enforced). **Deadline 4 December 2026, 11:59 PM Saudi Arabia time.** Nothing needs to be deployed.
- **Phase 2:** in person, about 6 hours to build, submission at 15:30, then a 6-minute demo plus 2 minutes of Q&A. A judge picks a server, the team stops it and places an order while it is down. The failure test must be live.

### 1.4 Rules

- Only the services on the menu. "Anything else is blocked."
- Work only in the Region assigned by the organizers. Only small instance sizes ("small" is not defined).
- Never put AWS access keys in code or on GitHub.
- Configuration and deployment may change. The store must not be rewritten.
- Teams of 3 to 4. Hint cards in Phase 2 cost 2 points each.

**Allowed:** EC2, EC2 Auto Scaling, Elastic Beanstalk, Lightsail, Lambda, VPC (subnets, security groups), Elastic Load Balancing, CloudFront, S3, EBS, EFS, RDS (MySQL), DynamoDB, DMS, Snowball (discussion only), IAM, Systems Manager (Session Manager, Parameter Store), CloudWatch, SNS, Pricing Calculator, Budgets, Cost Explorer, Bedrock (optional bonus only).

**Not available, with consequences:** Route 53 (no custom domain in the sandbox), ACM (no managed certificates), Secrets Manager, SES (email goes through SNS), CloudFormation/CDK (not listed), API Gateway, AWS WAF, Aurora.

### 1.5 Requirements

**Must-have**
1. Live on AWS: browse and order through a public link, all 30 products and existing orders present.
2. No single point of failure: if one server or one whole data centre stops, the store keeps taking orders.
3. Ready for Ramadan: at a 10x peak, capacity is added automatically and removed afterwards.
4. Nothing lost when a server dies: no lost orders or photos.
5. Automatic daily backups with restore to an earlier point in time.
6. Secure by default: database unreachable from the internet and only the store talks to it; no server open to remote login; no keys or passwords in code.
7. Business case: yearly comparison using the AWS Pricing Calculator, architecture diagram, decision record.

**Should-have:** (1) HTTPS; (2) two pricing options compared for the always-on part; (3) automatic email to Khalid when the store goes down or spending passes a limit; (4) photos load quickly abroad.

**Stretch:** (1) migration plan with the 7 Rs and minimal downtime; (2) disaster recovery plan for a whole-Region failure with a target recovery time; (3) load test showing automatic scaling; (4) email to Abu Khalid for every new order; (5) optional GenAI bonus: a separate tool using Bedrock to write product descriptions in customers' languages and save them to the database without changing the store's code.

### 1.6 Scoring (100 points)

| Criterion | Points | Full marks |
|---|---|---|
| Architecture choices and trade-offs (tie-breaker) | 30 | Every service justified, real alternatives considered, no single point of failure, ready for Ramadan |
| Working migration | 25 | All data migrated, takes orders, survives the live failure test |
| Business case and cost | 15 | Honest yearly comparison including downtime; can explain what is always on and what scales |
| Security | 15 | Private database, least privilege, no open remote login, no keys or passwords in code |
| Extra features | 10 | Working should-haves and stretch goals, including the GenAI bonus |
| Presentation and Q&A | 5 | Pitched to a non-technical owner, on time, confident "Why not X?" answers |

## 2. The existing application (starter kit)

- Python Flask, one file (`app.py`), HTML templates, MySQL 8. Packages pinned in `requirements.txt`: Flask 3.1.3, PyMySQL 1.2.4, cryptography 50.0.1, gunicorn 27.0.1.
- Data: `store.sql` (about 16 KB) with 30 products and 60 past orders; `load_data.py` loads it and **replaces all store tables**; 30 product photos (600x600 JPEG, about 600 KB total).
- Tables: `products`, `orders`, `order_items`, `product_descriptions` (empty; once filled, a language switcher appears automatically).
- Configuration through environment variables only: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_SSL_CA`, `IMAGE_BASE_URL`, `IMAGE_DIR`, `SECRET_KEY`, `ADMIN_PASSWORD`, `PORT`.
- Routes: `/`, `/product/<id>`, `/cart`, `/cart/add|remove/<id>`, `/checkout`, `/order/<id>`, `/lang/<code>`, `/admin/orders` (password), `/health`, `/images/<file>`.

Behaviours the design depends on:
- The cart lives in a signed session cookie. `SECRET_KEY` must be identical on all servers.
- A new database connection is opened per request and closed after it.
- Checkout is one transaction (stock update, order, order items). A failure rolls everything back.
- Every customer-facing page reads the database. If it is unreachable, customers get "We'll be right back" (HTTP 503).
- `/health` returns ok whenever the app process runs and never touches the database.
- The page footer shows which server answered (useful for the failure demo).

## 3. Proposed architecture

```
Customers (Madinah and abroad)
        |  HTTPS
        v
CloudFront (one *.cloudfront.net address, built-in certificate)
        |                                   \
        | pages: not cached, HTTP 80         \  /images/*  (cached up to 1 year)
        | + secret header                     v
        v                                    S3 photos <--- Khalid uploads
=== AWS Region (assigned by organizers) ====      |  upload event
Application Load Balancer (public subnets, 3 AZs)  v
   |                 |                 |        Lambda -> CloudFront invalidation
  AZ A              AZ B              AZ C
  public subnet     public subnet     public subnet
   app server        app server        (empty until needed)
   t4g.micro         t4g.micro
  private subnet    private subnet    private subnet
   RDS primary  <==> RDS standby       (spare)
        synchronous replication

Regional services: Parameter Store (secrets), CloudWatch alarms -> SNS email,
AWS Budgets, RDS automated backups (35 days)
Second Region (plan only, not built in the hackathon): replicated backups + photo copy
```

| Component | Configuration |
|---|---|
| Elastic Beanstalk | Python platform, load-balanced environment; creates the load balancer, Auto Scaling group, security groups |
| App servers | t4g.micro (fallback t3.micro), min 2, max 5, gunicorn via Procfile: `web: gunicorn --bind :8000 --workers 5 app:app`, nginx in front |
| Database | RDS MySQL, db.t4g.micro (fallback db.t3.micro), Multi-AZ DB instance with one standby, created separately from Beanstalk |
| Network | 3 AZs, each with a public subnet (load balancer, app) and a private subnet (RDS); no NAT gateway |
| Photos | S3 `images/`, same file names; CloudFront TTL 1 year; browser cache 1 hour; S3 upload triggers Lambda invalidation |
| Entry | CloudFront; pages use "CachingDisabled" and forward POST; load balancer accepts only CloudFront |
| Secrets | `SECRET_KEY`, `DB_PASSWORD`, `ADMIN_PASSWORD` as Parameter Store SecureString, referenced by Beanstalk environment secrets |
| Health check | Load balancer checks shallow `/health`; Auto Scaling uses that result |
| Scaling | Average CPU: above about 10% for 5 min add 1; below about 4% for 5 min remove 1; cooldown 360 s |
| Backups | RDS automated, 35 days, point-in-time restore |
| Alerts | CloudWatch alarms and Budgets, delivered by SNS email |
| Server access | Logs first; Session Manager for break-glass; port 22 closed, no key files |

Request flows:
1. **Page:** customer, CloudFront (nearest edge), load balancer, a healthy app server, RDS primary.
2. **Photo:** customer, CloudFront; on a cache miss CloudFront fetches from S3.
3. **Order:** one transaction on the primary, committed to the standby before the confirmation page.
4. **Photo update:** Khalid uploads to S3, Lambda invalidates that path. New visitors see it within minutes, returning visitors within 1 hour.

## 4. Decision summary

| Ref | Chosen | Main rejected alternative | Main reason | Status |
|---|---|---|---|---|
| §1 | Elastic Beanstalk | EC2 + Auto Scaling by hand | Safer updates, less hand-built wiring, easier for a small team | Settled |
| §2 | S3 + CloudFront for photos | EFS; EBS | Nothing extra to mount; easy upload; fast abroad | Settled |
| §3 | One-off dump and load | AWS DMS | Data copies in seconds; no opening into the office | Settled |
| §4 | CloudFront in front of the load balancer | Load balancer alone | Only route to HTTPS without ACM or a domain | Settled |
| §5 | On-Demand for 1 to 3 months, then 1-year commitment | Commit on day one | Test sizes (including Ramadan 2027) before committing | Provisional |
| §6 | Subnets in 3 AZs | 2 AZs | Free extra place to replace servers | Settled |
| §7 | RDS Multi-AZ DB instance | Single-AZ; Multi-AZ cluster | Automatic failover; cluster needs code changes and costs more | Settled |
| §8 | Min 2, max 5 app servers | Min 3 | 2 meets "survive one failure" | Max provisional |
| §9 | DR: data copies in a second Region, manual rebuild | Nothing; running replica; office PC; active/active | Protects data for about $1 to 3 per month | Target time open |
| §10 (7 Rs) | Replatform | Rehost; Refactor (banned) | No code change, less upkeep | Settled |
| §10 (sizes) | t4g.micro and db.t4g.micro | One size up; t3 (kept as fallback) | Measured load is far below micro | ARM not tested |
| §11 | Logs first, Session Manager break-glass | SSH or bastion; no shell at all | No open ports or keys | Settled |
| §12 | GenAI: product descriptions vs log summarizer | | | Open |
| §13 | gunicorn via Procfile, 5 workers, 1 thread | Beanstalk defaults; 2 workers; dev server | Same command everywhere, fits memory and connections | Settled |
| §14 | Scale on average CPU | Request count; network; latency | CPU is what runs out | Flagged to revisit |
| §15 | React to load only | Scheduled Ramadan capacity | The 2 baseline servers exceed the estimated peak | Settled |
| §16 | App public, database private | Private app + NAT or endpoints | NAT adds cost or upkeep for a narrow gain | Settled, residual risk |
| §17 | Chained security groups, CloudFront prefix list + secret header | Header only; temporary public DB | Each layer admits only the previous one | Settled |
| §18 | Plain source bundle, all packages pinned | Custom AMI; packages inside zip | No manual step, same versions | Settled |
| §19 | Parameter Store SecureString | Plain environment properties | Removes accidental leak paths | Settled |
| §20 | Shallow `/health` plus alarms | Health check that queries the database | A database blip must not replace every server | Settled |
| §21 | 35-day backup retention | Shorter | A mistake can surface after weeks of shipping | Settled |
| §22 | Same photo names, 1-year edge cache, Lambda invalidation | Short caches; manual invalidation; versioned names | Fast abroad with no manual step | Settled |
| §23 | Minutes of downtime, "we're moving" page, rehearsal | Near zero; hours window | Little sales at stake, no order lands on the old side | Sequence to review |
| §24 | SNS email: owner gets only outage and spending | Everything to one or both | Right alert to the person who can act | Settled, thresholds open |
| §25 | Honest cost comparison | Counting the internet line; claiming SAR 18,000 saved | Numbers a judge cannot knock down | Settled, AWS figures open |

**Services left out:** Lightsail (no autoscaling), Lambda for the app (poor fit for Flask; used only for photo invalidation), DynamoDB (requires a rewrite), EBS for photos (one server, one AZ), EFS for photos, DMS, Snowball (far too large for 16 KB).

## 5. Behaviour under failures and events

These walkthroughs come from the interactive simulator built for the design. They are **reasoned expectations, not test results.** Timings marked "estimate" are unmeasured. The baseline for each is: one app server in AZ A, one in AZ B, database primary in A, standby in B.

### 5.1 A customer orders (Everyday; see §4, §2, §7, §21)

**Step 1, At rest: Two servers, one database with a twin.** Two app servers run in zones A and B. The database primary is in A and a synchronous standby is in B. Zone C has empty subnets that cost nothing.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, A visitor arrives: One address, HTTPS, nearest edge.** The customer connects to CloudFront at a nearby location. Pages are never cached, so CloudFront forwards them to the load balancer, which picks a healthy server.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The product list comes from the database on every visit.

**Step 3, The photos load: Photos never touch our servers.** CloudFront fetches each photo from S3 once, keeps it for up to 1 year, and serves it from near the customer. Browsers keep it for 1 hour.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Photos come from a location close to the customer.

**Step 4, Place order: Saved in two zones before the customer hears yes.** Checkout is one transaction: reduce stock, write the order, write its items. The primary commits only once the standby in the other zone has it too.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The confirmation appears after both copies are written.

**Step 5, Every day: Backups happen with nobody involved.** RDS takes a daily backup and keeps change logs for 35 days, so the database can be rebuilt as it was at any moment in that window.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The confirmation appears after both copies are written.

### 5.2 Stop one server (Failures; see §8, §20, §19, §18, §24)

**Step 1, Before: Two healthy servers.** This is the failure test judges run on the day: pick a server and stop it.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, 0 s: The server in zone A is stopped.** Requests it was handling fail. The load balancer finds out at its next health checks.
- Store: One server lost. Healthy app servers: 1 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Failure]: 1 app server: stopped; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: A few clicks may fail until the health check notices.

**Step 3, Under a minute (estimate): All traffic moves to zone B.** The load balancer marks the server unhealthy and stops sending to it. The customer keeps their cart: it is in their browser, and every server uses the same secret key.
- Store: Still selling on one server. Healthy app servers: 1 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Failure]: 1 app server: stopped; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.
- Email: "Possible: health turns red" to Khalid (Only if Beanstalk marks the environment degraded. Abu Khalid is not emailed, because this repairs itself.)

**Step 4, About a minute: A replacement starts on its own.** Auto Scaling sees the failed health check and launches a new server. It installs the pinned packages and reads the secrets from Parameter Store.
- Store: Still selling on one server. Healthy app servers: 1 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Changing]: 1 app server: starting; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

**Step 5, A few minutes (estimate): Back to two.** The new server passes /health and takes traffic. Nobody had to wake up, and no order or photo was lost.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

### 5.3 Lose a whole zone (Failures; see §6, §7, §8, §20, §24)

**Step 1, Before: Zone A holds a server and the database primary.** This is the harder case: both layers lose something at once.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, 0 s: Zone A goes dark.** The app server and the database primary in A disappear together.
- Store: Pages failing briefly. Healthy app servers: 1 (min 2, max 5). Database: No primary right now. Orders: Confirmed ones are in B.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Every page reads the database, so every page waits. The cart survives in the browser.

**Step 3, Seconds later: The standby in B takes over.** RDS promotes it automatically. The server in B stays healthy because its health check ignores the database, so it is not thrown away. An unfinished checkout is rolled back cleanly.
- Store: Pages failing briefly. Healthy app servers: 1 (min 2, max 5). Database: No primary right now. Orders: Confirmed ones are in B.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Changing]: 1 app server: serving; Database: standby being promoted | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Every page reads the database, so every page waits. The cart survives in the browser.
- Email: "Database failover" to Khalid (RDS reports a failover.); "Many error pages" to Khalid (5xx responses are above the limit.)

**Step 4, About 1–2 minutes (estimate): Orders work again.** The server opens a new database connection for each request, so the next click reaches the new primary. The customer presses Place order again.
- Store: Selling again. Healthy app servers: 1 (min 2, max 5). Database: Primary in zone B, no standby yet. Orders: No confirmed order lost.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Working]: 1 app server: serving; Database: primary | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

**Step 5, Next: A replacement server starts in zone C.** Auto Scaling restores the minimum of two. The third zone, free until now, gives it somewhere to go.
- Store: Selling again. Healthy app servers: 1 (min 2, max 5). Database: Primary in zone B, no standby yet. Orders: No confirmed order lost.
- Zone A [Down]: No app server (subnet is free until needed); Database: unavailable | Zone B [Working]: 1 app server: serving; Database: primary | Zone C [Changing]: 1 app server: starting; Database: none, subnet ready
- Customer: Browsing and ordering work.

**Step 6, A few minutes (estimate): Two zones serving again.** Servers now run in B and C. The database runs in B; RDS has to restore a standby before it is protected twice again (timing not confirmed).
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone B, no standby yet. Orders: No confirmed order lost.
- Zone A [Down]: No app server (subnet is free until needed); Database: unavailable | Zone B [Working]: 1 app server: serving; Database: primary | Zone C [Working]: 1 app server: serving; Database: none, subnet ready
- Customer: Browsing and ordering work.

### 5.4 Why the health check is shallow (Failures; see §20, §7)

**Step 1, The rejected design: Suppose the health check also tested the database.** We did not choose this. This is what it would do during an ordinary database failover.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, 0 s: The database primary fails.** Every server now fails the deeper check at the same moment.
- Store: Pages failing briefly. Healthy app servers: 0 (min 2, max 5). Database: No primary right now. Orders: All safe.
- Zone A [Failure]: 1 app server: app crashed; Database: unavailable | Zone B [Failure]: 1 app server: app crashed; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Every page reads the database, so every page waits. The cart survives in the browser.

**Step 3, About 1–2 minutes: The database is back, the servers are not.** Auto Scaling is replacing every server. The new database primary is ready, but nothing healthy can use it.
- Store: Pages failing briefly. Healthy app servers: 0 (min 2, max 5). Database: Primary in zone B, no standby yet. Orders: All safe.
- Zone A [Changing]: 1 app server: starting; Database: standby being restored | Zone B [Changing]: 1 app server: starting; Database: primary | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: A short pause has turned into a longer outage.

**Step 4, With our shallow check: The same failure, our design.** Servers stay in place. The store works the moment the standby is promoted. Alarms, not the health check, tell Khalid the database failed over.
- Store: Selling as soon as the database is back. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone B, no standby yet. Orders: No confirmed order lost.
- Zone A [Changing]: 1 app server: serving; Database: standby being restored | Zone B [Working]: 1 app server: serving; Database: primary | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.
- Email: "Database failover" to Khalid (This alarm covers what the shallow check does not.)

### 5.5 One server loses the database (Failures; see §20, §19, §24, §11)

**Step 1, Before: Both servers healthy.** A wrong setting during a deploy could leave one server unable to reach the database.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, 0 s: Server B cannot reach the database.** It still answers /health, so it keeps receiving customers. This is the known weakness of the shallow check.
- Store: Errors for some customers. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Changing]: 1 app server: cannot reach the database; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Customers sent to the bad server see errors.

**Step 3, After the alarm period: The error alarm emails Khalid.** The 5xx alarm exists to cover exactly this case.
- Store: Errors for some customers. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Changing]: 1 app server: cannot reach the database; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Customers sent to the bad server see errors.
- Email: "Many error pages" to Khalid (5xx responses are above the limit.)

**Step 4, Khalid acts: Terminate it, a fresh one replaces it.** If the cause is a wrong stored value, the new server would be broken too: Khalid fixes the value and restarts instead.
- Store: Selling on one server. Healthy app servers: 1 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Changing]: 1 app server: starting; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

**Step 5, A few minutes: Fixed.** Both servers serve again.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

### 5.6 The app crashes everywhere (Failures; see §24, §1)

**Step 1, Before: Khalid ships a change.** Beanstalk has rolling deploys and one-click rollback. Suppose a fault still reaches every server.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, 0 s: No healthy server is left.** The load balancer has nowhere good to send customers. Nothing automatic can fix a bug.
- Store: Store down. Healthy app servers: 0 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Failure]: 1 app server: app crashed; Database: primary | Zone B [Failure]: 1 app server: app crashed; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The store is unavailable until a person acts.

**Step 3, After the alarm period: Both of them are emailed.** Healthy servers equals zero is the one outage Abu Khalid hears about. If Khalid is unreachable, Abu Khalid calls the trusted person Khalid named in advance.
- Store: Store down. Healthy app servers: 0 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Failure]: 1 app server: app crashed; Database: primary | Zone B [Failure]: 1 app server: app crashed; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The store is unavailable until a person acts.
- Email: "STORE DOWN" to Khalid and Abu Khalid (No healthy server behind the load balancer.); "Store health red" to Khalid (Beanstalk reports Severe.)

**Step 4, Khalid rolls back: One click returns the previous version.** The servers pass the health check again.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

### 5.7 Lose the whole Region (Failures; see §9)

**Step 1, Before: Copies leave the Region continuously.** Database backups and photos are copied to a second Region. This is planned for the real shop and presented, not built, in the hackathon.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, 0: Everything in our Region fails.** Servers, load balancer, both database copies and the photo bucket. CloudFront is global, so the store's address survives.
- Store: Store down. Healthy app servers: 0 (min 2, max 5). Database: Unreachable. Orders: Last few minutes at risk.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Down]: 1 app server: stopped; Database: unavailable | Zone C [Down]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The address answers, but there is nothing behind it.

**Step 3, Time to notice, then wait: Khalid follows a written rule.** The guide says when to start: the store has been down for a set time and AWS reports a Region problem. Open question: which alert reaches him, since our alarms live in the failed Region.
- Store: Store down. Healthy app servers: 0 (min 2, max 5). Database: Unreachable. Orders: Last few minutes at risk.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Down]: 1 app server: stopped; Database: unavailable | Zone C [Down]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The address answers, but there is nothing behind it.

**Step 4, About 1–3 hours (estimate): He rebuilds from the copies.** Restore the database from the replicated backups, create the app environment, recreate the secrets, use the photo copy. The guide is practised once a year before Ramadan.
- Store: Store down. Healthy app servers: 0 (min 2, max 5). Database: Unreachable. Orders: Last few minutes at risk.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Down]: 1 app server: stopped; Database: unavailable | Zone C [Down]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: The address answers, but there is nothing behind it.

**Step 5, Recovered: CloudFront is pointed at the new copy.** Customers use the same address. No DNS change is needed.
- Store: Selling from the second Region. Healthy app servers: Rebuilt in Region 2. Database: Restored from backups. Orders: Minutes of orders lost.
- Zone A [Down]: 1 app server: stopped; Database: unavailable | Zone B [Down]: 1 app server: stopped; Database: unavailable | Zone C [Down]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing and ordering work.

### 5.8 Office power cut (Failures; see §10, §25)

**Step 1, Last Ramadan: One PC, one socket.** The office PC ran the app, database and photos. A power cut took the store offline for two days, about SAR 18,000 in lost sales.
- Store: Offline for 2 days. Healthy app servers: None: one office PC. Database: On the same PC. Orders: No new orders.
- Zone A [Not in use]: Today everything runs on the office PC. | Zone B [Not in use]: Today everything runs on the office PC. | Zone C [Not in use]: Today everything runs on the office PC.
- Customer: Customers abroad see nothing.

**Step 2, With this design: The same power cut changes nothing online.** The store no longer depends on anything in the shop. The family can lose electricity and still sell.
- Store: Selling normally. Healthy app servers: None: one office PC. Database: On the same PC. Orders: All safe.
- Zone A [Not in use]: Today everything runs on the office PC. | Zone B [Not in use]: Today everything runs on the office PC. | Zone C [Not in use]: Today everything runs on the office PC.
- Customer: Browsing works. The cart lives in the customer's browser.

### 5.9 Khalid replaces a photo (Photos and data; see §22, §2)

**Step 1, Before: The old photo is cached worldwide.** CloudFront may keep a photo for up to 1 year.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Cached copy of the old photo.

**Step 2, Upload: Khalid uploads the new file with the same name.** No database command and no server work: he drags it into S3.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Cached copy of the old photo.

**Step 3, Automatically: The upload triggers a Lambda.** It tells CloudFront to drop its copy of that one photo.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Cached copy of the old photo.

**Step 4, Within minutes: New visitors see the new photo.** Returning visitors see it within 1 hour, when their browser copy expires.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: New visitors see the change within minutes.

### 5.10 The photo refresh fails (Photos and data; see §22, §24)

**Step 1, Upload: A new photo is uploaded.** The Lambda should refresh CloudFront.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, It fails: The old photo stays.** Without a warning it could stay up to a year. Orders and pages are unaffected.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Only the photo is stale.

**Step 3, Alarm: Khalid is told.** The alarm on Lambda errors is what makes the long cache acceptable.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Only the photo is stale.
- Email: "Photo refresh failed" to Khalid (Clear the cached photo by hand.)

**Step 4, By hand: Khalid clears that photo in CloudFront.** The new one appears.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Fixed.

### 5.11 An order is deleted by mistake (Photos and data; see §21)

**Step 1, Day 0: An order disappears.** The standby copies the deletion instantly. A second copy protects against failure, not against mistakes.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: One order missing.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 2, Up to 5 weeks later: The customer complains.** International shipping takes 2 to 4 weeks, so this is how long a mistake can hide.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: One order missing.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

**Step 3, Restore: Rebuild the database as it was.** Point-in-time restore creates a new, separate database from any second in the last 35 days. The live one is not overwritten, and the lost order is recovered from the copy.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: Recoverable.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Browsing works. The cart lives in the customer's browser.

### 5.12 Going around the front door (Attacks; see §17, §4, §16, §11)

**Step 1, Direct to the load balancer: Dropped before it arrives.** The load balancer only admits CloudFront's published address list. Dropped traffic is not billed as load balancer usage.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Real customers notice nothing.

**Step 2, From their own CloudFront: Rejected for lacking the secret header.** Their request passes the address list, because it also comes from CloudFront, but it does not carry our secret header.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Real customers notice nothing.

**Step 3, At the database or a server: There is no door.** The database sits in private subnets with no internet route and accepts only the app servers. No server has SSH open.
- Store: Selling normally. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Working]: 1 app server: serving; Database: primary | Zone B [Working]: 1 app server: serving; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Real customers notice nothing.

### 5.13 A bot floods the pages (Attacks; see §8, §14, §24, §13)

**Step 1, 0: Thousands of page requests through CloudFront.** Network floods are absorbed by AWS Shield Standard and photo floods by the cache. Page requests are not cached, so they reach the servers.
- Store: Under load. Healthy app servers: 2 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Changing]: 1 app server: busy; Database: primary | Zone B [Changing]: 1 app server: busy; Database: standby copy | Zone C [Standing by]: No app server (subnet is free until needed); Database: none, subnet ready
- Customer: Real customers share the servers with bots.

**Step 2, About 10 minutes: Servers scale to the maximum of 5.** Auto Scaling adds servers one at a time. Five servers with 5 workers each use at most 25 of about 60 database connections.
- Store: Under load. Healthy app servers: 5 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Changing]: 2 app servers: busy, serving; Database: primary | Zone B [Changing]: 2 app servers: busy, serving; Database: standby copy | Zone C [Working]: 1 app server: serving; Database: none, subnet ready
- Customer: Real customers share the servers with bots.

**Step 3, Spending limit passed: Both are emailed.** The budget alert warns; it does not stop traffic.
- Store: Under load. Healthy app servers: 5 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Changing]: 2 app servers: busy, serving; Database: primary | Zone B [Changing]: 2 app servers: busy, serving; Database: standby copy | Zone C [Working]: 1 app server: serving; Database: none, subnet ready
- Customer: Real customers share the servers with bots.
- Email: "Spending limit passed" to Khalid and Abu Khalid (Could be a flood or a bug. Khalid should look.)

**Step 4, What we cannot do: An accepted risk, stated openly.** Blocking bots by rate needs AWS WAF, which is not on the allowed list. For the real shop we recommend adding it.
- Store: Under load. Healthy app servers: 5 (min 2, max 5). Database: Primary in zone A, standby in B. Orders: All safe.
- Zone A [Changing]: 2 app servers: busy, serving; Database: primary | Zone B [Changing]: 2 app servers: busy, serving; Database: standby copy | Zone C [Working]: 1 app server: serving; Database: none, subnet ready
- Customer: Real customers share the servers with bots.

## 6. Sizing, traffic and scaling

**Estimate of load (§8):** assuming 10 pages per visit and 20% of a day's traffic in the busiest hour: about 0.2 requests/s normally and 1.7 requests/s at the Ramadan peak, for the whole store. Photos are served by CloudFront.

**Measured (local, 1 December 2026):** real store code, gunicorn with 2 workers, laptop Intel i5, SQLite standing in for MySQL, 3,000 requests: about 104 MB total app memory (about 38 MB per worker) and about 2 ms CPU per request.

**Assumption:** Graviton plus real MySQL over the network is 3x slower, so 6 ms per request. A t4g.micro has 2 vCPUs with a 10% baseline each, so about 33 requests/s per server can be sustained at baseline. Burstable instances run in Unlimited mode by default; CPU above baseline is charged (about $0.04 per vCPU-hour EC2, $0.075 RDS).

**Capacity checks:** 5 workers is about 190 MB of 1 GB. Database connections: 5 servers x 5 workers = 25 of about 60.

**Model used:** CPU% per server = requests per second / serving servers x 0.3 (operating system idle load ignored). Add one server after 5 consecutive minutes above 10% with 4 minutes to start; remove one after 5 minutes below 4%; 6-minute cooldown; bounds 2 and 5. Load profile: 10 min normal, 30 min climb, 40 min at peak, 20 min decline, 30 min normal.

| Scenario | Peak req/s | Highest CPU per server | Most servers | Server count changes (minute: count) |
|---|---|---|---|---|
| Normal day | 0.2 | 0.03% | 2 | none |
| Ramadan peak, our estimate | 1.7 | 0.26% | 2 | none |
| 10× that estimate | 17 | 2.55% | 2 | none |
| Load test | 150 | 15.76% | 5 | 32: 3, 38: 4, 44: 5, 97: 4, 103: 3, 109: 2 |
| Beyond the maximum | 250 | 18.77% | 5 | 26: 3, 32: 4, 38: 5, 100: 4, 106: 3, 112: 2 |

**Consequence:** under these assumptions the real 10x Ramadan peak never triggers scaling. Scaling begins only above about 67 requests/s with 2 servers (about 40 times the estimated peak). Must-have 3 and stretch goal 3 therefore depend on a load test pushing well past that, or on revising the thresholds (§14 is already flagged for revision). The database's capacity under such load has not been measured.

**Ramadan (§15):** no scheduled capacity. The 2 baseline servers exceed the estimated peak, a schedule would need re-dating each year, and traffic rises gradually across time zones.

## 7. Security

| Layer | Accepts |
|---|---|
| CloudFront | Public HTTPS |
| Load balancer | Port 80 only from CloudFront's managed prefix list (`com.amazonaws.global.cloudfront.origin-facing`) and only with the secret header |
| App servers | Port 80 only from the load balancer's security group; no port 22 |
| Database | Port 3306 only from the app servers' security group; private subnets, no internet route |

- Outbound rules left at default (servers need HTTPS to AWS APIs and PyPI).
- The instance role may read only the three secret parameters. No access keys anywhere.
- Human database access (one-off load, rare checks): Session Manager on an app server.
- Lambda role limited to `cloudfront:CreateInvalidation` on the distribution.

**Accepted risks and limitations**
- App servers are in public subnets; one wrong security group rule would expose them. A compromised server could read the database password.
- CloudFront to load balancer is plain HTTP (no certificate for the load balancer address).
- Page floods through CloudFront are not blocked (WAF not available); they scale servers and raise cost; Budgets only warns. Shield Standard covers network floods; the cache covers photo floods.
- The address is not branded (`*.cloudfront.net`).
- A PyPI outage exactly when a server launches would delay that launch.

**Real-world upgrades to mention:** private app servers with NAT, AWS WAF rate limiting, a custom domain with a certificate.

## 8. Data protection and disaster recovery

- Single AZ failure: handled automatically (Multi-AZ database, at least 2 app servers, 3 AZs of subnets).
- Mistakes (deleted or damaged data): point-in-time restore within 35 days into a new database.
- Whole-Region failure (planned for the real shop, presented on slides, not built, because of the one-Region sandbox rule; this reading needs organizer confirmation):

| Option | Kept ready in second Region | Recovery (estimate) | Orders lost | Extra per month (rough) |
|---|---|---|---|---|
| A. Nothing | Nothing | Hours to days, AWS decides | Probably none, not guaranteed | $0 |
| **B. Data copies (chosen)** | Replicated RDS backups, S3 replication | About 1 to 3 h | Minutes | About $1 to 3 |
| C. Running DB copy (offered upgrade) | Cross-Region read replica, photo copy | About 30 to 60 min | Seconds | About $15 (about SAR 675 per year) |
| D. DB copy and small app | C plus server and load balancer | About 10 to 20 min | Seconds | About $40 |
| E. Office PC | Exports outside AWS | About 1 to 2 h | Since last export | PC kept: SAR 1,500+ per year |
| Active/active | Both Regions take orders | Near zero | None | Ruled out: needs code changes |

Recovery is done by Khalid from a tested written guide with a rule for when to start, rehearsed once a year before Ramadan. CloudFront is global, so the store's address survives and is re-pointed. CloudFront origin failover covers only GET/HEAD/OPTIONS, not orders (verified). The guide must include recreating the secret parameters. **The target recovery time (time to notice + wait + rebuild) is not set.**

## 9. Alerts (§24)

| Alert | Fires when | Khalid | Abu Khalid |
|---|---|---|---|
| Store down | Healthy servers behind the load balancer = 0 | Yes | Yes |
| Environment health | Beanstalk turns Severe or Degraded | Yes | No |
| Error pages | Many 5xx responses | Yes | No |
| Database event | RDS failover or unavailable | Yes | No |
| Photo Lambda failing | Lambda errors | Yes | No |
| Spending | AWS Budgets limit passed | Yes | Yes |

Khalid names a trusted person Abu Khalid can call if Khalid is unavailable. Thresholds and the budget limit are open.

## 10. Migration and cutover (§3, §10, §23)

Strategy: **Replatform**. No application code changes; hosting, database, photos and secrets move to managed services through configuration.

Days before: build the full setup; upload photos to S3; lower the DNS TTL of the store address; rehearse (dump, load into RDS through Session Manager, test browsing, photos, cart, order, admin; reload to remove the test order).

Cutover day (quiet hour, off-season, before Ramadan and Hajj):
1. Stop the office store; show a static "We're moving" page. No more orders on the old side.
2. `mysqldump` the office database.
3. Load into RDS through Session Manager (run once; if Auto Scaling replaces that server mid-load, the session ends).
4. Verify product and order counts, pages, photos, admin.
5. Switch the store address to CloudFront.
6. Keep the page up until the old TTL has expired; keep the office database untouched as rollback.

Rollback: before step 5, restart the office store (nothing lost). After step 5, point the address back and copy the few new orders by hand.

Expected downtime: about 5 to 15 minutes (about SAR 30 to 95 of sales even at peak rate). In the hackathon build, the source is `store.sql` loaded with `load_data.py`.

Open: switching a real client domain to CloudFront needs a certificate for that domain; how it is provided is unverified.

## 11. Business case and cost (§5, §25)

| Item | Today per year (SAR) | Treatment |
|---|---|---|
| Server PC | 1,500 | Saving |
| PC electricity | 480 | Saving |
| Khalid's time (10 h/month) | 6,000 | Falls to about 1 to 2 h/month, SAR 600 to 1,200 (provisional) |
| Internet line | 4,200 | Left out of both sides; the shop still needs it |
| **Counted today** | **7,980** | |
| AWS bill | not yet estimated | Pricing Calculator |

Khalid's time on AWS (estimate): alerts and bill about 30 min monthly; deploys and photo changes a few per year, about 1 h each; DR rehearsal about 4 h yearly; rare incidents 1 to 2 per year, about 2 h each.

**Downtime** is shown as a priced risk, not a saving: about SAR 375 per hour on peak nights (about SAR 18,000 for the 2-day outage), roughly a tenth of that on normal days. Risks removed: office power cut or PC failure no longer stops the store; failed server replaced in minutes; data-centre failure survived; automatic daily backups replace the weekly USB copy.

**Always-on part:** the minimum 2 app servers plus the database. Load balancer, CloudFront, S3 and Ramadan extra servers are usage-driven.

**Pricing recommendation (provisional):** On-Demand for the first 1 to 3 months, running through Ramadan 2027 (starting around 8 February 2027), then commit for 1 year: Compute Savings Plan for app servers (up to 66% off); for the database, a Database Savings Plan (1-year, up to 35%, only Generation 7 and newer; eligibility of the chosen size unconfirmed) or RDS Reserved Instances (up to 30% for 1-year no upfront). Price both options regardless, plus a possible second plan on top. Committing too high is the costly error; too low only loses some discount.

**Rough, unconfirmed dollar figures recorded so far (not a bill):** NAT gateway about $33/month each; public IPv4 about $3.6/month each; "everything else" always-on about $55/month (§16); extra small server about $0.01/hour; DR option B about $1 to 3/month.

**Still needed:** AWS yearly total split into always-on and usage-driven; On-Demand against commitment; spending limit (expected bill plus margin); worst case of 5 servers for a month; DR copy and rehearsal costs; Pricing Calculator link.

## 12. Requirement coverage

"Designed" means a decision covers it. Nothing is proven until built.

| Requirement | Design | Status |
|---|---|---|
| Must 1 Live with all data | Beanstalk, RDS, one-off load | Designed |
| Must 2 No single point of failure | 2+ servers in separate AZs, Multi-AZ database | Designed |
| Must 3 Ramadan scaling | CPU scaling 2 to 5 | At risk: does not trigger at estimated 10x; thresholds to revisit |
| Must 4 Nothing lost | Orders in RDS, photos in S3, cart in cookie | Designed |
| Must 5 Backups | RDS automated, 35 days | Designed |
| Must 6 Secure by default | Private DB, no remote login, encrypted secrets | Designed |
| Must 7 Business case | Items chosen | Pending AWS figures, diagram, decision record in the required template |
| Should 1 HTTPS | CloudFront certificate | Designed |
| Should 2 Two pricing options | On-Demand against commitment | Pending figures |
| Should 3 Email on outage and spend | CloudWatch, SNS, Budgets | Partly: limit and thresholds open; see gap 1 |
| Should 4 Fast photos abroad | CloudFront, long cache | Designed |
| Stretch 1 Migration plan | Replatform, rehearsed cutover | Designed |
| Stretch 2 DR with target time | Data copies | Target time missing |
| Stretch 3 Load test | Planned for Phase 2 | Pending |
| Stretch 4 Email per order | None | **Missing** |
| Stretch 5 GenAI descriptions | Undecided | Open |

## 13. Gaps, inconsistencies and open questions

### 13.1 Design gaps found
1. **A database-only outage never raises "store down".** The shallow health check keeps servers healthy, so Abu Khalid gets no email; only Khalid gets database and 5xx alerts. This also applies if both database AZs fail.
2. **No alert is decided for a whole-Region failure.** §9 defers it to the alerts item, but §24 does not address it. Ideas recorded in §9: an alarm on CloudFront 5xx rate in US East (N. Virginia), or a CloudWatch Synthetics canary in another Region (Synthetics availability under the allowed list is not established).
3. **Stretch goal 4 (email for every new order) has no design.**
4. **Scaling does not trigger at the estimated 10x peak** (section 6).

### 13.2 Inconsistencies in the decisions log
- §8 and §10 (sizes) calculate with 2 gunicorn workers (10 connections). §13 changed to 5 workers (25 connections), which is current.
- §19 says "two parameters" in places; there are three secrets.
- Two sections are numbered §10.
- §8 quotes the connection limit of about 60 for db.t3.micro; the chosen class is db.t4g.micro with the same memory.

### 13.3 The brief itself
- The English video structure includes a 45-second "Live demo (in local development environment)" part, while the same page says there is no live demo in Phase 1. The Arabic version's table differs from the English one on this. To confirm with the organizers.

### 13.4 Not yet confirmed
- DMS exact cutover steps; Multi-AZ failover duration and address switch time; Single-AZ restore time; that Multi-AZ costs exactly double at this size.
- Python on Amazon Linux 2023 with arm64 in Beanstalk; `cryptography` installing on ARM; memory left on a real t4g.micro.
- That a trusted certificate cannot be issued for `*.elb.amazonaws.com`.
- Parameter Store standard tier and default key being free.
- Health check interval and thresholds; security group rule slots used by the CloudFront prefix list.
- Whether deployment surge servers count toward the maximum.
- NAT, IPv4, endpoint and instance prices for the assigned Region.

### 13.5 Work still to do
- Pricing Calculator session; spending limit; confirm max 5 and the pricing recommendation.
- Revisit §14 scaling details (bursting, thresholds, flapping); set the DR target time (§9).
- Review the cutover sequence; decide the GenAI feature (name the Bedrock model, why, customer experience).
- Phase 1 material not covered by any decision yet: team and tagline (slide 1), persona illustration and journey map (slide 4), Saudi Vision 2030 alignment (slide 8), measurable impact outcomes and adoption path (slide 9), next steps (slide 10), final architecture diagram, slides, video.

### 13.6 Questions for the organizers
May the Phase 1 video use a local demo? Which Region? Which document wins if the generic hackathon guide conflicts with the problem statement? Is infrastructure as code allowed? What counts as a "small instance size"? May the DR plan assume a second Region for the client's real setup?

## 14. Material available for each Phase 1 slide

| Slide (from the brief) | Material in this report | Missing |
|---|---|---|
| 1 Team and project | | Name, tagline, members, visual |
| 2 Problem | Sections 1.1, 1.2, 11 | Argument against a second office PC is only partly written (§9) |
| 3 Solution overview | Sections 3, 12 | One-sentence value proposition, final diagram |
| 4 Meet your customer | Personas in 1.1 | Illustration, typical day, pain points, journey map |
| 5 Migration and resilience | Sections 5, 6, 8, 10 | GenAI idea and model |
| 6 Architecture | Sections 3, 4 | Drawn diagram |
| 7 Business case | Section 11 | AWS figures from the calculator |
| 8 Vision 2030 | | Everything |
| 9 Impact and results | Parts of 11 | Measurable outcomes, scaling to other shops, adoption path |
| 10 Next steps and thanks | Section 13.5 | Content, contacts |

## 15. The showcase website (for reference)

A single interactive page was built to present this design: (1) a simulator with an architecture diagram across 3 AZs and the 13 walkthroughs in section 5, showing zone state, the customer's screen and alert inboxes at each step; (2) the scaling model of section 6 as charts; (3) security layers; (4) the filterable decision record; (5) requirement coverage; (6) cost and DR comparison; (7) the cutover sequence; (8) open items. All of its substance is reproduced in this report.

---

## Appendix A: decisions log (verbatim)

Read with section 13.2 in mind.

---

### 1. App hosting: Elastic Beanstalk (chosen) over EC2 + Auto Scaling

**Decision:** Run the Flask store on **AWS Elastic Beanstalk** (Python platform, load-balanced environment, across 2+ AZs).

**Already ruled out before this discussion:** Lightsail (no autoscaling) and Lambda (a poor fit for a normal Flask app).

#### The two options

- **A: EC2 + Auto Scaling.** We build each piece by hand: security groups, Launch Template, startup script, target group + load balancer, Auto Scaling Group.
- **B: Elastic Beanstalk.** We upload the app (zip + `Procfile` to run gunicorn), choose settings, and Beanstalk creates the same ASG, load balancer, security groups and Launch Template underneath.

Both run on the same EC2 servers, load balancer and Auto Scaling, so the store's uptime, failure recovery and monthly cost are essentially the same. The difference is how much we build and maintain ourselves.

#### Why B: business reasons

1. **Safer updates.** When Khalid ships a code change, Beanstalk's rolling deploys and one-click rollback are built in. With A, a bad update during Ramadan could take the store down unless we design our own update process.
2. **Less that can go wrong.** In A, one mistake in the startup script means new servers boot but serve nothing. That would hit exactly when scaling kicks in under load. B removes most of that hand-built wiring.
3. **Easier for a small, non-expert team.** One environment page shows health, logs and deploys. That suits Abu Khalid and Khalid.
4. **Less to maintain and move.** Changes happen in one place (the environment config), not across five separately built pieces.

#### Arguments for A that we considered and rejected

| Argument for A | Why it doesn't hold |
|---|---|
| "No extra layer to maintain" | Having the work done by Beanstalk is less to maintain than doing it by hand. The platform-version risk is minor at this scale. |
| "Beanstalk adds cost surprises" | Everything Beanstalk creates is visible and can be priced in the Pricing Calculator. Nothing is hidden. |
| "With A we can explain recovery timing because we set it" | The client cares about the number ("replaced in X minutes"), not who set it. A known default is a complete answer. |
| "With A the behavior is chosen, with B we inherit defaults" | False difference. Beanstalk lets us set the health check path, interval, thresholds, ASG health check type (ELB) and grace period (console or `.ebextensions`). In B we choose the same values; we just start from working defaults. |
| "Less lock-in with A" | Beanstalk is a normal ASG + ELB under a thin management layer. Changing one config is easier than rebuilding five pieces. |
| "A is more defensible / explainable" | That's not a business reason. The answer to "why A over B?" must be a business gain, and A has none here. |

**Checked and not a concern:** IAM roles. Beanstalk needs a service role and an instance profile. The problem statement says every listed service, including AWS IAM and Elastic Beanstalk, is enabled in the sandbox account.

#### Beanstalk defaults we must override

The decision holds only if we change these:

- **Database:** don't let Beanstalk create the database. Its lifecycle would be tied to the app environment, so deleting the environment deletes the data. Use a separate RDS instance.
- **Health check:** point it at `/health`, not `/`, and set the ASG to use load-balancer health checks so dead servers are replaced.
- **Secrets:** don't leave `SECRET_KEY` and the DB password as plain-text environment properties. Prefer Parameter Store, read with the instance role.

#### For the presentation and Q&A

Beanstalk doesn't spare us from explaining what's underneath. Judges will ask about the ASG, load balancer, health checks, AZs and recovery time. We present these values (from the checklist) as our choices, set inside Beanstalk.

#### When A would be the right choice (general AWS)

If asked "when would you *not* use Beanstalk?":

1. **Non-standard workloads:** background workers, batch jobs, several different processes, or runtimes Beanstalk's platforms don't cover. Beanstalk assumes one web app per environment.
2. **The company already runs infrastructure as code** (Terraform, CloudFormation). A second system that owns resources can conflict with it, and direct edits to the ASG or load balancer can be undone by Beanstalk's next update.
3. **Custom or hardened servers** required by compliance (approved OS image, security agents, patching schedule). Possible in Beanstalk, but against the grain.
4. **Unusual scaling or cost setups:** complex instance mixes, heavy Spot use, shared infrastructure across services.
5. **Platform retirements:** Beanstalk retires platform versions on Amazon's schedule. Some companies want full control over when the OS or runtime changes.
6. **A large ops team** that already builds and runs this setup gains little from Beanstalk's convenience.

The common thread: A wins when the company's needs or existing tools don't fit Beanstalk's model, or when it has the people to use full control. Dar Al-Oud has none of these: one standard web app, no existing infrastructure tooling, no ops team. (Container-heavy companies would usually pick ECS/EKS instead of either, which aren't on our allowed list.)

#### Still open (moved to the checklist)

- Secrets storage details. See checklist: "Where are `SECRET_KEY` and the database password stored".
- Instance size, min/max, scaling trigger, health check and gunicorn workers are still chosen by us inside Beanstalk. These are covered by the checklist.

---

### 2. Photos: S3 + CloudFront (chosen)

**Decision:** Store the product photos in **Amazon S3** and serve them through **Amazon CloudFront**. The app points to them with `IMAGE_BASE_URL`, so no code change is needed.

**Ruled out before this discussion:** EBS (tied to one server and one AZ, so photos would be lost or split across servers).

#### Facts that shaped it

- 30 photos, about 600 KB in total (600×600 JPEGs).
- The app has no photo upload feature. New photos are added by copying files.
- The app supports two modes without code changes: `IMAGE_BASE_URL` (browser loads photos from a URL, e.g. S3/CloudFront) or `IMAGE_DIR` (app serves photos from a folder, e.g. an EFS mount).
- Requirements: **nothing lost when a server dies** (must-have); **photos load quickly for customers abroad** (should-have).

#### 2b. CloudFront: yes

- **It's the only allowed way to make photos fast abroad.** CloudFront caches copies at edge locations near customers in Indonesia, Egypt, Turkey and elsewhere. Without it, every photo comes from the one Region.
- **It takes load off the origin:** most photo requests never reach AWS's Region.
- **The cost is tiny at this size,** most likely inside the free tier.

Note: CloudFront alone doesn't decide S3 vs EFS. It can also sit in front of the load balancer and cache `/images/*` served from EFS. So 2a needs its own reasons.

#### 2a. S3 over EFS: business reasons

1. **New servers have nothing extra that can fail.** EFS is a network drive that every new server must mount at boot. That needs a mount target per AZ, a security-group rule for NFS (port 2049) and Beanstalk mount config. If the mount fails, the server starts, `/health` passes, and customers see broken images. This is most likely exactly when servers are being replaced or added: during a failure or a Ramadan spike. With S3 the server never touches photos; the browser loads them from a URL.
2. **Easier for Khalid to add photos.** With S3 he uploads a file in the AWS console. EFS has no console upload: he'd need to reach a server with the folder mounted and copy the file there.
3. **A photo problem can only break photos.** With S3, the store and orders keep working even if photos have an issue (see the health-check point below for why EFS can't promise this).
4. **App servers don't serve photos (minor).** On a cache miss (first request, or an expired copy) CloudFront fetches from the origin. With S3 that's S3 directly. With EFS, CloudFront must go through the load balancer to an app server, which reads the file from EFS. With only 30 photos, misses are rare, so this point is minor.

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "S3 is cheap and durable" (as a reason over EFS) | True, but EFS also keeps copies across AZs, and at 600 KB both cost close to zero. It's not what separates them. |
| "CloudFront requires S3" | False. CloudFront can front the load balancer and cache photos served from EFS. |
| "EFS keeps photos as a folder, like today" | Familiar, but the folder needs mounting on every server, and adding photos becomes harder, not easier, for Khalid. |
| "Fix EFS's silent-failure risk by health-checking a photo" | Pointing the load balancer health check at a photo (e.g. `/images/acc-001.jpg`, config only) would catch a failed mount. But if EFS itself has a problem, **every** server fails the check at once, the load balancer has no healthy servers, and the whole store goes down, including orders, because of photos. That's worse than the problem it fixes. The setup work and the Khalid point also remain. |

#### Still open (moved to the checklist)

- **Photo naming and cache settings.** If Khalid replaces a photo under the same file name, CloudFront keeps serving the old one until its cache expires. See checklist: "How are photos stored and named, and what cache settings apply?"
- How CloudFront is used as the entry point for HTTPS is decision #4, not this one.

### 3. Database move: one-off dump and load (chosen) over AWS DMS

**Decision:** Move the data with a **one-off dump and load**: freeze the office store, export with `mysqldump`, load into RDS (`mysql` client or `load_data.py`), verify, switch customers. In the hackathon build, the source is `store.sql`, loaded once with `load_data.py` (it replaces all store tables, so never run it on a live store).

#### Facts that shaped it

- 30 products, 60 orders. `store.sql` is 16 KB, so export and load take **seconds**.
- Same engine on both sides (MySQL → RDS MySQL), and it's a one-time move.
- Requirements: all products and existing orders on AWS (must-have); a 7 Rs migration plan with **minimal downtime** (stretch goal).
- Cost of downtime: last Ramadan, 2 days offline cost about SAR 18,000, about **SAR 375/hour** on the busiest nights.

#### How DMS actually works (checked against AWS docs)

DMS copies the whole database (full load) while the source stays open, keeps up with every new change (ongoing replication, CDC), and then you close the source **briefly**, let it copy the last few changes, and switch. So **DMS doesn't remove the freeze; it shortens it when copying is slow.**

- Without DMS on a 500 GB database: closed for many hours while copying.
- With DMS: closed for seconds.

AWS's listed uses: near-zero-downtime moves of databases where copying takes long, switching database type (e.g. Oracle → PostgreSQL, "designed for heterogeneous migrations"), and continuous replication. **Our case fits none of these.**

#### Why dump and load: business reasons

1. **DMS saves nothing here.** Our copy takes seconds, so the freeze is the same few minutes with or without DMS. Those minutes are spent waiting for customers' devices to pick up the new address, not copying data.
2. **Fewer risks to the office setup.** DMS would need an open path from AWS into the office database (an opened port or a VPN), binary logging set to `ROW` on the office MySQL, and replication permissions. Dump and load needs none of these.
3. **Simpler and familiar.** No extra service to set up and monitor; Khalid already runs `mysqldump` weekly for backups, and `store.sql` + `load_data.py` is exactly this path.

#### How minimal downtime is achieved

- **Shorten the store address's DNS TTL a few days before**, so customers' devices pick up the new address in minutes instead of hours. (Assumes the store's domain stays at its current registrar; Route 53 isn't needed for this.)
- **Migrate well before Ramadan and Hajj.** With customers in many time zones, the season matters more than the hour.
- **Short freeze:** the office store stops taking orders during the switch, so no order lands on the wrong side.
- Expected freeze: about **5–15 minutes**. Worst case at peak rate is about **SAR 30–95** in lost sales, much less off-season, and some customers simply come back later.

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "DMS gives zero downtime because the office keeps selling during the switch" | Misunderstanding. That means two databases taking orders at once. AWS says DMS bidirectional replication "isn't intended as a full multi-master solution" and "doesn't include conflict detection or resolution". Order numbers would collide (lost orders) and the last item could be sold twice. DMS is designed for one side taking orders at a time. |
| "DMS is too expensive" | False. One small replication instance for a few hours costs a few dollars, new accounts get free credits, and DMS data transfer is free. Cost is not the reason. |
| "Migrate at the quietest hour" | Weak on its own: customers are spread across time zones (Indonesia, Egypt, Turkey…). The season matters more. |
| "Minimal downtime requires DMS" | No. The downtime is set by the switch, not the copy. The short DNS TTL and a brief freeze deliver it, whatever tool copies the data. |

**Not yet confirmed on an AWS page:** the exact DMS cutover steps ("stop writes, wait for it to catch up, switch"). That's standard practice, but the pages checked don't spell it out.

#### Still open (moved to the checklist)

- The exact cutover steps (when to freeze, how to switch, how to verify). See checklist: "Cutover sequence".
- Which of the 7 Rs. The two realistic ones are **Rehost** (lift and shift: same app on plain servers, e.g. app and MySQL on EC2) and **Replatform** (keep the code, swap parts for managed services through configuration only). Decisions #1 and #2 are already Replatform choices. See checklist: "Which of the 7 Rs".

### 4. HTTPS and entry point: CloudFront in front of the load balancer (chosen)

**Decision:** Customers reach the store through **one CloudFront address** (`*.cloudfront.net`). CloudFront serves HTTPS with its own built-in certificate, sends `/images/*` to S3 (decision #2) and forwards everything else to the load balancer, which accepts traffic **only from CloudFront**.

#### Facts that shaped it

- Should-have: **the store is served over HTTPS.**
- ACM and Route 53 aren't allowed, so there's **no custom domain**; we use AWS-provided addresses.
- HTTPS needs a certificate that matches the **exact address** customers type.

#### What CloudFront does

CloudFront is a network of edge locations in many cities. A customer connects to the **nearest** one, not to our Region.

- **Photos:** the edge keeps a copy. The first request fetches it from S3; later ones are served instantly from the edge.
- **Pages (product list, cart, checkout, admin):** the edge **forwards** the request to the load balancer and passes the answer back. No copy is kept.
- **HTTPS** is handled at the edge, using CloudFront's own certificate for `*.cloudfront.net` (no ACM involved).

#### Why CloudFront in front: business reasons

1. **It's the only way to meet the HTTPS requirement under the hackathon's rules.** CloudFront provides the certificate for its own address, with no domain, no certificate to buy and no renewals.
2. **It's already in the design.** We use CloudFront for photos (#2). One setup serves photos from S3 and pages from the load balancer, so customers use one address for everything.
3. **No meaningful extra cost.**
   - CloudFront → customer: normal CloudFront pricing, mostly covered by the free tier at our size.
   - S3 / load balancer → CloudFront (origin fetches): **free**.
   - CloudFront → load balancer carrying customer data (POSTs such as order forms): about **$0.02/GB**. An order is about 1 KB, so a million orders ≈ 1 GB ≈ $0.02.

#### Option A: load balancer alone (rejected)

- **As an entry point it's valid:** it spreads traffic, survives a stopped server, and customers can browse and order over plain `http://`. It meets the must-haves.
- **For HTTPS it doesn't work in the hackathon.** The load balancer's address (`*.elb.amazonaws.com`) belongs to Amazon, so we can't get a trusted certificate for it, and we have no domain of our own. A self-signed certificate would show customers a browser security warning.
- **In the real world it could work** if Abu Khalid owns a domain: a certificate from an outside provider (e.g. the free Let's Encrypt), uploaded to IAM and attached to the load balancer (IAM certificates are supported but must be **renewed by hand**, every 90 days for Let's Encrypt).
- Its strengths (one less service, nothing cached by mistake, simplest to debug) don't outweigh missing the HTTPS requirement.

#### What B requires (conditions for the decision to hold)

1. **Caching off for pages.** Pages, cart, checkout and admin use the managed "CachingDisabled" policy, and POST is allowed through to the load balancer. Rule: cache what's the same for everyone (photos); never cache what's personal or changes over time (pages). Otherwise, for example, Fatma could be shown Ahmed's cached cart, a sold-out item could still show "In stock", or Khalid's admin order list could be shown to a stranger.
2. **The load balancer accepts only CloudFront.** AWS's recommended method: CloudFront adds a secret header, and the load balancer rejects any request without it (optionally also restricting its security group to CloudFront's managed address list). Otherwise people could bypass CloudFront and use plain HTTP.

#### Known limitations (stated honestly)

- **CloudFront → load balancer is plain HTTP.** The load balancer has no certificate, and CloudFront refuses self-signed certificates for its origins. Customer → CloudFront is encrypted; the hop from CloudFront to the load balancer isn't.
- **The address is not branded** (`d111abc.cloudfront.net`). The same is true for Option A in the hackathon.

#### Verified against AWS docs

IAM-uploaded certificates on the load balancer (manual renewal); CloudFront's built-in certificate for `*.cloudfront.net`; "HTTP only" origin protocol; no self-signed certificates for origins; secret-header method to restrict the load balancer; "CachingDisabled" policy; POST forwarding; multiple origins by path (`/images/*` → S3, default → load balancer); free origin fetches from AWS origins and the POST charge.

**Not confirmed on an AWS page:** that a trusted certificate can't be issued for `*.elb.amazonaws.com` (the docs imply it by requiring a domain name you control, but don't state it).

#### Still open (moved to the checklist)

- Exact cache settings for photos vs pages. See checklist: "How are photos stored and named, and what cache settings apply?"
- Security group rules and the secret header. See checklist: "Security group rules".

### 5. Pricing: start On-Demand, commit after a trial period (provisional)

**Decision (provisional, to be confirmed with Pricing Calculator numbers):** Recommend that Abu Khalid **starts On-Demand for the first 1–3 months**, then, once the setup is proven and sized right, **commits to a 1-year plan for the always-on part**. Ramadan extras stay On-Demand either way.

The cost estimate shows **both options regardless**. The should-have requires comparing two pricing options for the always-on part. This decision is only about which one we recommend.

#### Facts that shaped it (checked against AWS pages)

- **Always-on part** = the minimum number of app servers (EC2, run by Beanstalk) + the database (RDS). The load balancer, CloudFront and S3 are charged by use, so these plans don't apply to them. Ramadan extra servers come and go, so they're not always-on.
- **How a Savings Plan works:** you commit to a fixed $/hour for 1 year (or 3). Usage up to it gets the discount; usage above it is charged On-Demand automatically. **It can't be cancelled** (only a return within 7 days for small plans).
- **App servers:** Compute Savings Plan (EC2, Fargate, Lambda; up to 66% off; flexible across instance family, size, AZ and Region).
- **Database: not covered by the Compute Savings Plan.** The options are:
  - **Database Savings Plans:** 1-year, no upfront, up to 35% off, but only for "Generation 7 and newer" instances. Not confirmed that our small instance size qualifies.
  - **RDS Reserved Instances:** 1-year no upfront, up to 30% off; also 1- or 3-year with partial or all upfront. Covers Multi-AZ.
- Our instances are small and cheap, so the discount saves a modest amount in absolute money. Exact figures come from the Pricing Calculator.

#### How the commitment amount is set

The commitment is set by **our design, not by traffic**. The always-on part runs at 3 AM with zero visitors and at 9 PM with 500. Traffic only decides the extra servers, which are always On-Demand. Analogy: permanent staff (always-on, can be on a 1-year contract) vs temporary workers hired on busy days (On-Demand).

- **The minimum can't go lower.** "No single point of failure" requires servers in **2 AZs**, so at least **2 app servers** always run, plus the database. A simple store is unlikely to need more as a permanent base. So the base is a safe amount to commit to.
- **Going higher** is unlikely for a store this size, but the calculator should also price a second plan on top, to show the difference.
- *Caveat:* the **count** can't go lower, but the **size** could (e.g. if a smaller server proves enough). The Compute Savings Plan is a $/hour amount and is flexible across instance sizes and families. If the servers became cheaper, part of the commitment would go unused. Assumes the 2-AZ / minimum-servers decision (still open in the checklist).

#### On-Demand vs Savings Plan: what really separates them

- **On-Demand's only real advantage is no 1-year commitment.** It matters only if the client wants to stop, or the store closes, before the year ends.
- **Otherwise the Savings Plan always wins** for the always-on base, and the real question becomes **which plan** (Compute Savings Plan for the app servers; Database Savings Plan or RDS Reserved Instance for the database).

#### Why still start On-Demand, then commit

1. **Ease the client into AWS.** Abu Khalid is new to the cloud. Starting without a commitment avoids overwhelming him with an upfront commitment and lets him get used to AWS first.
2. **Let him test before committing.** After 1–3 months of seeing the store work, committing is an easy, confident decision rather than a leap of faith.
3. **The cost of the test months is small.** The difference between On-Demand and discounted prices for 1–3 months is a small amount (exact figure from the calculator), while it removes the risk of a year-long commitment he might regret.
4. **Ramadan is a free bonus test.** A store moved in December 2026 that starts On-Demand would go through Ramadan 2027 (starting around 8 February 2027) before committing, confirming the sizes under real peak load.
5. **Ramadan extras are irrelevant to the commitment.** They're always charged On-Demand, so they don't affect when to commit.

#### Correction to the risk argument

- **Committing too high is the real risk:** you pay every hour for capacity you don't use, for a year.
- **Committing too low costs only a small missed discount:** usage above the plan is charged at On-Demand rates (no worse than not committing), and a second plan can be added without waiting for the first to end. AWS FAQ: "Can I have multiple Savings Plans active at the same time? Yes." The only loss is the discount on the gap until the top-up. Example: $0.03/hr plan in January; in April a $0.02/hr plan is added, so from April $0.05/hr is covered; only January–April's $0.02/hr gap missed the discount. So the risk is lopsided (too high costs far more than too low), which is another reason to wait for real data rather than guess.
- *Not confirmed on an AWS page:* that each plan runs on its own 1-year term from its own purchase date (general knowledge).

#### When the commitment is made

- **App servers:** a Compute Savings Plan sized to the proven always-on minimum.
- **Database:** a Database Savings Plan if the instance qualifies, otherwise an RDS Reserved Instance.
- 1 year by default; longer only if Abu Khalid wants it (Database Savings Plans are 1-year only; Compute Savings Plans and RDS Reserved Instances also offer 3 years).

#### Still open

- Exact yearly cost of each option and the cost of a 1–3 month trial, from the Pricing Calculator. Then confirm or revise this recommendation. See checklist: "On-Demand, Savings Plan, or a mix for the always-on part?"
- Whether our database instance size qualifies for Database Savings Plans.

### 6. Number of AZs: subnets in 3 AZs (chosen)

**Decision:** Create subnets in **3 AZs** (assumes the assigned Region has at least 3). How many servers run, and in how many AZs, is decided separately.

#### Two separate settings

- **AZs with subnets:** where Auto Scaling and RDS are *allowed* to place resources. Subnets are free.
- **Minimum running servers:** paid every hour. With a minimum of 2, only 2 AZs host a server at once. The third AZ costs nothing until it's used.

#### Why 3

- **Free extra placement option.** If one AZ fails and another is short of capacity, Auto Scaling still has somewhere to start replacement servers.
- **Limits on going further:** the Region fixes the maximum AZ count, and every extra AZ adds less benefit than the one before.

#### What can make an extra AZ cost money (decided elsewhere)

- **NAT gateways**, if private servers need internet access: one per AZ is standard, charged hourly. See checklist: "How do servers in private subnets reach the internet".
- **A server in every AZ** raises the minimum to 3 (about 50% more app cost). See checklist: "Minimum and maximum number of app servers".

### 7. Database availability: RDS Multi-AZ DB instance, one standby (chosen)

**Decision:** Run RDS MySQL as a **Multi-AZ DB instance**: a primary in one AZ and a synchronous standby in another. RDS fails over to the standby automatically.

#### Facts that shaped it

- Must-have: if one server or a whole data centre stops, **the store keeps taking orders**.
- In this store, **everything customers see comes from the database**: product list, product pages and cart totals (`cart_lines()` reads products). If the database is down, the whole store is down, not just checkout.
- The cart lives in the customer's **session cookie**, not the database. It's emptied only after the order commits (`app.py:267`).
- The app opens a **new database connection for every request** (`app.py:61-71`), so after a failover the next request reaches the new primary without restarting anything.
- The checkout is **one transaction** (stock update + order + order items, then commit). If the database fails before commit, everything rolls back.
- Downtime cost: about **SAR 375/hour** on Ramadan's busiest nights.

#### The three options

- **A: Single-AZ.** One instance. Cheapest, no added write latency. If it or its AZ fails, someone must restore from a backup into a new instance: manual, slower, and recent orders can be lost.
- **B: Multi-AZ DB instance (one standby).** AWS: "synchronous standby replica in a different Availability Zone". Automatic failover. The standby can't serve reads. Writes can be slightly slower. Two instances to pay for.
- **C: Multi-AZ DB cluster (two readable standbys).** Writer + 2 readers in 3 AZs; a commit waits for at least one reader ("semisynchronous"). Survives losing two AZs.

#### Why B: business reasons

1. **No one has to act at 2 AM.** Failover is automatic. With A, a night-time failure in Ramadan waits until Khalid wakes up and knows how to restore, which is how last year's outage cost about SAR 18,000.
2. **No confirmed order is ever lost.** Each commit is in both AZs before the customer sees the confirmation.
3. **Customers lose seconds to minutes, not their order.** During the failover pages show the store's "We'll be right back" page (503). The cart is kept in the cookie, an unfinished checkout is rolled back cleanly (no stock wrongly taken), and the customer clicks "Place order" again once it's back.
4. **Less downtime during AWS maintenance.** AWS: Multi-AZ "can enhance availability during planned system maintenance".

#### What customers actually see (accurate claim for Q&A)

"A short pause, then the same customer completes the same order; no confirmed order is lost." **Not** "nothing happens": every page fails during the failover, because all pages read the database.

**Edge case:** if the database commits an order and fails before the customer sees the confirmation, the order exists but the customer sees an error, keeps the cart, and may order twice. Rare; a judge could ask.

#### Why not C

| Reason | Detail |
|---|---|
| Its main advantage doesn't apply | Readable standbys only help if the store sends reads to a second address. The store has one `DB_HOST`, so that needs a code change, which isn't allowed. |
| It pays for a rare event | Three instances run and are paid **every hour** (all three AZs are used, unlike empty app subnets) to survive two AZs failing at once, which is close to a whole-Region failure (covered by the DR stretch goal instead). |
| Probably not "small" | No `db.t` classes are supported; the smallest are classes like `db.m5d`. The brief doesn't define "small", so this is our reading, not a fact. |

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "With B a customer mid-checkout doesn't notice anything" | False. The database is unreachable during the failover, so every page, including checkout, fails until it's back. The cart and confirmed orders survive; the pause doesn't disappear. |
| "C's third AZ may not even be used" | Wrong for C. That's true of empty app subnets, but C runs one database instance in each of the three AZs, all paid every hour. |
| "A is fine because backups can restore it" | Restore needs a person and time, and loses orders since the last restore point. It fails "the store keeps taking orders". |

#### Verified against AWS docs

Synchronous standby; standby not readable; possible higher write/commit latency; helps during planned maintenance; cluster = writer + two readers in three AZs, semisynchronous, readers serve reads; cluster's supported classes (no `db.t`); all options priced per DB instance-hour.

**Not confirmed on an AWS page:** the failover duration for a Multi-AZ DB instance; how fast the database address switches to the standby; that Multi-AZ costs exactly double for our instance size (a storage example on the pricing page doubles exactly); the Single-AZ restore time and latest restore point.

### 8. App servers: minimum 2 (chosen), maximum 5 (provisional)

**Decision:** Auto Scaling runs **at least 2** app servers (in 2 of our 3 AZs) and **at most 5** (provisional, to confirm with the Pricing Calculator and the load test).

#### Facts that shaped it

- Must-have: if **one** server or **one** data centre stops, the store keeps taking orders. It covers one failure at a time, then automatic repair. It doesn't require surviving a second failure during the repair.
- Traffic: about **300 visitors/day** normally, **3,000/day** in the last 10 nights of Ramadan.
- Estimate (assumptions: 10 pages per visit, 20% of the day in the busiest hour): about **0.2 requests/s** normally, **1.7 requests/s** at the Ramadan peak hour. Photos come from CloudFront/S3, so servers only render HTML from simple queries on 30 products. A small server with a few gunicorn workers typically handles tens of requests/s. **So one small server can carry the whole store, even at peak.** *Estimate, not measured: the load-test stretch goal is the proof.*

#### Minimum: 2 over 3, business reasons

1. **2 meets the requirement.** One server dies → the other keeps taking orders → Auto Scaling replaces it in a few minutes. It passes the live failure test.
2. **A third server adds no needed capacity.** The smallest size already handles the traffic, so the comparison is 2 small vs 3 small, and the third one would only buy resilience.
3. **The resilience it buys isn't worth it.**
   - *Second failure during the few-minute repair:* rare, and a few minutes at about SAR 375/hour peak is a few riyals.
   - *Two AZs failing at once:* a third server **can't save the store**, because the database (§7) lives in 2 AZs. If those two fail, the store is down however many app servers survive. **The app layer is as resilient as the database it depends on.**
4. **About 50% less always-on app cost** than 3, and a smaller Savings Plan commitment later (§5).

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "3 prevents a single point of failure at all times" | Not what the requirement asks (one failure, then repair). Taken literally, 3 doesn't achieve it either: it just moves the problem to a third failure. |
| "It's 2 big servers vs 3 small" | Wrong comparison. The smallest size suffices, so it's 2 small vs 3 small. |
| "Max = enough servers for 3,000 visitors/day" | That gives 1–2 servers, i.e. max ≤ min, so Auto Scaling could never add capacity, which fails the "Ready for Ramadan" must-have. Also, the maximum is a number of servers, not visitors. |

#### Maximum: the rule

- **It only matters when something has gone wrong.** In normal operation and the expected Ramadan peak it's never reached, and a higher maximum costs nothing unless servers actually run.
- **Lower bound (floor):** above the minimum, high enough that adding capacity is visible (must-have, load test), with room for our estimate being wrong, growth, Hajj, and an AZ failing during Ramadan.
- **Upper bound (ceiling): the database, not money.**
  - Each server opens up to about one connection per gunicorn worker, so **max ≤ DB connection limit ÷ connections per server, minus a margin**. Beyond that the store fails with "too many connections" *because* it scaled.
  - If the database is the bottleneck, more app servers don't help anyway.
- **Cost is a weak ceiling with small servers.** In a runaway (bug or bots), the extra servers cost little (example: 3 extra × 48 h × ~$0.01/h ≈ $1.50; *price to confirm for our Region*).
- **The maximum doesn't limit an attack's other costs:** CloudFront requests, load balancer usage and data transfer grow with every request. Only the spending alert (Budgets) covers those, and it warns, it doesn't block.
- If the floor ends up above the ceiling, the database is too small: revisit its size.

#### Why 5 (provisional)

- **Floor:** the estimate says the Ramadan peak needs about 1 server. 5 gives about 5× margin for estimate error, growth, Hajj, and an AZ failing during Ramadan.
- **Ceiling:** 5 servers × 2 workers = 10 DB connections vs about 60 allowed. A runaway costs a few dollars a week.
- **Money argues for a higher maximum, not a lower one.** Too low: a real spike hits the cap and peak sales are lost (about SAR 375/h ≈ $100). Too high: extra server-hours at about $0.01 each (*to confirm*). What really limits the maximum is the shared database and the fact that, during a bot flood, extra servers only serve bots.
- **What the later check must answer: is 5 *enough*,** not "is 5 too expensive". Pricing Calculator: worst case, 5 servers for a month, shown to Abu Khalid. Load test: requests one server really handles.

#### How 5 gets tuned (what we tell Abu Khalid)

> "The store adds servers by itself when it gets busy, up to a safety limit that also caps the bill. We set that limit with a large margin, test it under simulated Ramadan traffic, and adjust it from what the store actually needs. Changing it is a setting, not a rebuild."

- **Load test** (simulation): how many requests one server really handles, so servers needed at peak = peak load ÷ per-server capacity.
- **Real Ramadan data** (better): CloudWatch shows how many servers actually ran, and how busy they were, on the busiest nights. Because the client starts On-Demand for 1–3 months (§5), a December migration runs through Ramadan 2027 before any commitment. That one data set confirms the server size, min/max and the Savings Plan amount together.
- **Maximum = servers needed at peak + margin**, not the needed number itself.

#### Attack exposure (residual risk)

- Network floods: blocked by Shield Standard (automatic, free). Going around CloudFront: blocked by the secret header (§4). Photo floods: served from CloudFront's cache.
- **Page floods through CloudFront are not blocked**: pages aren't cached, so every request reaches a server and the database. Servers scale to the maximum; beyond it, or if the database saturates first, real customers get errors. CloudFront and load balancer costs grow per request; only the spending alert warns.
- The fix would be **AWS WAF** rate limiting on CloudFront, which **isn't on the allowed list**. Present it as an accepted residual risk with a real-world recommendation.

#### Still open

- Confirm the maximum: Pricing Calculator worst case and load test.
- The RDS connection limit for our database size. **Verified:** default `max_connections` = `DBInstanceClassMemory/12582880` (about MB/12); AWS: db.t3.micro ≈ **60**. The app opens at most one connection per gunicorn sync worker (opened per request, closed after it), and the README runs 2 workers. So 10 servers × 2 workers = 20 connections, far below 60. **The ceiling is real but far away at our sizes;** it only binds with many workers per server or a very high maximum.
- Whether Beanstalk deploy policies that start extra servers count against the maximum. See the deployment items.
- Whether an AZ failure slows down replacements (many customers relaunching at once). *Plausible, not confirmed.*

### 9. Whole-Region failure (stretch goal #2): B, backup and restore (chosen); C offered as an upgrade

**Decision:** Keep **copies of the data in a second Region**: RDS automated backups replicated there (snapshots + transaction logs, so point-in-time restore works there) and photos copied by S3 Cross-Region Replication. If our Region fails, **Khalid** rebuilds the store there from a **tested written guide** and points CloudFront at it. The business case shows **C (a running cross-Region read replica)** priced next to B as an option Abu Khalid can choose if he wants more safety.

**Target recovery time:** *still open.* It's made of three parts: **time to notice + waiting time before starting (X) + rebuild time**. It gets an estimate first, then a measured number from the first practice run.

#### Framing

- The one-Region rule (*"Work only in the Region your organizers assign"*) limits **the hackathon sandbox**, not Abu Khalid's real account. So the plan is for the real store and is **presented on slides, not built or demoed.** *This is our reading; it's on the list of questions for the organizers.*
- Not using a second Region is still a valid choice (option A), but only as a business decision ("not worth the money"), not because the rules force it.

#### Facts that shaped it

- A Region failure takes down the app servers, the load balancer, **both** RDS instances (Multi-AZ covers an AZ, not a Region) and the photo bucket. **CloudFront is global**, so the store's link survives: recovery means putting a working copy behind it, with no DNS change (Route 53 isn't allowed).
- CloudFront can switch to a backup origin automatically **only for GET/HEAD/OPTIONS, not POST** (verified). Orders can't fail over by themselves, so a person has to switch.
- AWS's DR whitepaper gives **no numeric recovery times** for the strategies (verified). Every time below is our own estimate.
- Downtime costs about SAR 375/h on peak Ramadan nights, and about a tenth of that on normal days. A whole-Region failure is much rarer than the AZ failure already handled.

#### The options

| Option | Kept ready in 2nd Region | Recovery *(estimate)* | Orders lost | Extra cost/month *(rough, confirm in calculator)* |
|---|---|---|---|---|
| A. Nothing | Nothing | AWS decides (hours to days) | Probably none, not guaranteed | $0 |
| **B. Data copies** | Replicated backups + photo copy | ~1–3 h rebuild | Minutes | ~$1–3 |
| C. Running DB copy | Cross-Region read replica + photo copy | ~30–60 min | Seconds | ~$15 (≈ SAR 675/year) |
| D. DB copy + small app | C + 1 server + load balancer | ~10–20 min | Seconds | ~$40 |
| E. Office PC | Exports + photos outside AWS, PC kept | ~1–2 h | Since last export | PC kept: ≥ SAR 1,500/year |
| Active/active | Both Regions take orders | Near zero | — | Ruled out: needs writes to two databases, and the store has one `DB_HOST` (code change) |

#### Why B: business reasons

1. **Data survives the worst case for almost nothing.** In a Region failure the data usually comes back with the Region. B covers the rare case where it doesn't, and with it the backups, which also live in that Region. About $1–3/month.
2. **C costs more than it saves.** B vs C means up to about 2 more hours of downtime plus a few minutes of orders, in an event that may never happen. Even at the worst moment that's about SAR 750 once, against SAR 675 **every year** for C. Shown to Abu Khalid as an upgrade he can choose if he wants more safety.
3. **The office PC can't be the fallback.** Keeping it costs at least SAR 1,500/year (replaced every 3 years), more than C, for a worse result. It brings back the weaknesses of today's setup, and it's the "second PC" quick fix the brief asks us to explain doesn't work.

#### Who recovers, and how

- **Khalid** (24, CS student, maintains the store part-time). He's the only technical person and already knows the setup. An outside contractor would need account access, may not be reachable at 2 AM in Ramadan, and costs money to keep on call.
- **From a tested written guide** (console steps). It must include **a rule for when to start**: "if the store has been down for X and AWS reports a Region problem, start the recovery." Most Region problems are partial and short, so starting too early wastes hours.
- **A practice run once a year, before Ramadan.** It proves the guide still matches the setup, gives Khalid real experience, and **measures the real recovery time** for our target. Cost: a few hours of his time (SAR 50/h) plus a few dollars of AWS usage, deleted afterwards.
- His need, "a setup he can run without staying up at night", still holds for everyday failures (server, AZ), which repair themselves. Only a very rare event needs him.
- **Not chosen, for now:** a script (faster, but someone has to write and maintain it); a CloudFormation template (most reliable, but banned in the sandbox, so it could only be proposed).

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "A loses data, so it's out" | Overstated: data usually comes back with the Region. B insures the rare case where it doesn't, which is a cheap-insurance argument, not a fix for a likely loss. |
| "B plus falling back to the office PC" | B's copies are RDS backups in AWS and can't be loaded onto the PC. That needs separate exports (option E). And keeping the PC costs more than C. |
| "C only gains a few minutes" | It gains up to about 2 hours of recovery time plus a few minutes of orders. B still wins, but with the right numbers. |
| "Target = whatever B takes" | Circular. The target must be acceptable to the business **and** achievable by B. |
| "An AI assistant (Bedrock) instead of a written guide, for GenAI points" | The GenAI bonus is defined as writing product descriptions in customers' languages, so this probably doesn't score. The prompt still needs the written guide inside it. It can give a wrong step at the worst moment. And Bedrock in our Region goes down with it. Cost was not the problem. |

#### Verified against AWS docs

Cross-Region read replicas for MySQL (with higher lag, and cross-Region data transfer charged); replicated automated backups for MySQL with point-in-time restore in the destination Region; S3 Cross-Region Replication (needs versioning on both buckets); CloudFront origin failover only for GET/HEAD/OPTIONS; the whitepaper's four strategies with no numeric recovery times; CloudFront metrics sent to US East (N. Virginia).

#### Still open

- **Target recovery time:** notice + X + rebuild, with numbers.
- **Will the "store down" alert arrive if our Region fails?** An alarm inside our Region probably won't (*inferred: alarms and SNS topics look per-Region, not stated outright*). An alarm on CloudFront's 5xx error rate in N. Virginia, or a CloudWatch Synthetics canary in another Region, would. Decided at the alerts item.
- Price C, B's storage and transfer, and the practice run in the Pricing Calculator.
- Organizers: is the DR plan for the client's real setup (other Regions allowed)?

---

### 10. Which of the 7 Rs: Replatform (chosen) over Rehost *(written by agy)*

**Decision:** Follow the **Replatform** ("lift, tinker, and shift") migration strategy.

**Ruled out before this discussion:** Retire, Retain, Repurchase, and Relocate (do not fit migrating a custom Python shop from an office PC to AWS); **Refactor** (ruled out by the hackathon rule: *"You may change the store's configuration and deployment, but not rewrite the store itself"*).

#### Why Replatform over Rehost: business reasons

1. **Zero code changes to the store.** `app.py` stays completely untouched; we only supply the environment variables the app already supports (`DB_HOST`, `IMAGE_BASE_URL`, `SECRET_KEY`, `DB_SSL_CA`, etc.).
2. **Matches the architecture choices already made.** Moving hosting to Elastic Beanstalk (§1), photos to S3 + CloudFront (§2), and MySQL to Multi-AZ RDS (§7) are classic Replatform swaps — changing the infrastructure platform around unchanged application code.
3. **Less ongoing maintenance for Khalid.** Rather than managing raw EC2 OS patching, manual MySQL backups, and failover scripts (which Rehost leaves on his shoulders), Khalid spends a few hours once learning the AWS console workflows for managed services instead of dealing with recurring operational problems later.

#### Arguments we considered and tested

| Argument / challenge | Answer |
|---|---|
| "You changed hosting, DB, photos, secrets, and maybe Bedrock — isn't that **Refactor**?" | No. Zero lines of `app.py` or the database schema are rewritten; only the surrounding managed layers are swapped via existing environment configuration. (Even the optional GenAI bonus populates `product_descriptions` from outside without changing the store's code.) |
| "Khalid already knows Flask + MySQL on one machine — wouldn't **Rehost** on EC2 be simpler?" | Rehost keeps OS patching, DB backups, and failover risks with Khalid. As a CS student, spending a few hours once to learn Beanstalk/RDS/S3 console workflows is much cheaper than hours of firefighting incidents under Rehost. |

---

### 11. Server access without SSH: Logs-first + Session Manager break-glass (chosen) *(written by agy)*

**Decision (Option C):** Run a **logs-first workflow** day-to-day (inspect Elastic Beanstalk / CloudWatch logs; never hand-edit running servers; let Auto Scaling terminate and replace unhealthy instances), while keeping **AWS Systems Manager Session Manager** enabled (`AmazonSSMManagedInstanceCore` on the EC2 instance role) as an IAM-gated escape hatch for Phase 2 build-day troubleshooting and one-off VPC tasks (such as checking private RDS connectivity or running a DB load). **Port 22 (SSH) stays closed everywhere, with no `.pem` keys.**

#### The options compared

- **Option A: Session Manager as routine server access.** Convenient, but treating it like everyday SSH encourages manual one-off fixes on an instance that disappear when Auto Scaling replaces or scales servers (configuration drift).
- **Option B: No shell access at all (logs + replace only).** Smallest possible access surface and zero SSM network dependency, but slows down 6-hour Phase 2 build-day debugging (waiting on log bundles to check env vars, Gunicorn, or DB connectivity) and closes off an easy VPC shell path into private RDS.
- **Option C (chosen): Logs-first + Session Manager for break-glass / build day.** Combines immutable-server discipline in normal ops with fast, keyless, IAM-logged shell access when genuinely needed.
- **SSH / Bastion host (ruled out):** Violates Must-have #6 (*"No server is open to remote login from anywhere"*) and requires managing SSH keys.

#### Why Option C: business reasons

1. **Meets security with zero key management.** No inbound port 22, no `.pem` files for Khalid to store, lose, or rotate.
2. **Prevents servers drifting apart.** Because nothing is patched interactively on individual EC2 boxes, every instance launched during a Ramadan spike behaves identically.
3. **Keeps Phase 2 build day fast.** If something fails to boot or reach private RDS during the ~6-hour build, Session Manager lets the team inspect inside the VPC in seconds.

#### Still open / Revisit note

- **Revisit once the Network / private-subnet NAT decision is made:** Session Manager's agent requires **outbound HTTPS (port 443)** from EC2 instances to the AWS Systems Manager API (the same outbound AWS-API direction Parameter Store and Beanstalk also rely on; completely separate from CloudFront's inbound customer HTTPS in §4). If servers are placed in private subnets **without a NAT Gateway**, confirm how SSM/Parameter Store reach AWS endpoints (e.g., paid VPC Interface Endpoints vs another subnet/NAT option).

---

### 12. Optional GenAI bonus: AI log-summarizer idea (open discussion note) *(written by agy)*

**Idea raised:** Add an on-demand **Lambda + Amazon Bedrock** function that reads and summarizes CloudWatch/Beanstalk logs when requested so Khalid gets a quick overview when debugging instead of spending time reading raw logs (only incurs cost when invoked, could reduce troubleshooting time).

#### Facts checked against the brief and starter repo

- **Phase 1 Slide 5** asks for *"an idea for using Amazon Bedrock to help the shop, such as product descriptions in customers' own languages. Say which model you would use, why, and what the customer experiences. This is not required to score full marks."* (A log summarizer helps Khalid internally rather than changing what the customer experiences.)
- **Phase 2 Stretch Goal #5** is specific (no *"such as"*): *"a separate small tool, for example a Lambda function, that uses Amazon Bedrock to write product descriptions in customers' languages and saves them to the database, without changing the store's code."*
- **Starter repo (`store.sql` + `app.py`):** Already includes the empty `product_descriptions` table and the `/lang/<code>` language switcher that activates automatically once rows exist.
- **Operational caveats:** Multi-AZ RDS + Auto Scaling already handle routine server/AZ crashes automatically without Khalid reading logs; for a 294-line Flask app (`app.py`), CloudWatch alarms/logs are short; and in a full-Region outage, Bedrock in that Region may also be impacted.

#### Still open (to continue with Claude)

- Decide whether to keep **Bedrock product-description generation** as the primary GenAI feature for Stretch Goal #5 points and list the **AI log summarizer** only as an optional "Phase 2+ / Slide 10 future improvement" (or confirm with organizers whether alternative Bedrock ops tools earn the bonus).

### 10. Instance sizes: app t4g.micro, database db.t4g.micro (chosen; t3 as fallback)

**Decision:** App servers are **t4g.micro** (Graviton/ARM). The database is **db.t4g.micro** (Multi-AZ, so 2 instances). If t4g doesn't work on the platform, the fallback is **t3.micro / db.t3.micro**, which has the same size. Only the instance type changes, with no redesign.

#### Facts that shaped it

- Rule: "Only small instance sizes are allowed" ("small" undefined; organizer question).
- Load (§8 estimate): ~0.2 requests/s normally, **~1.7 requests/s at the Ramadan peak** for the whole store. Photos come from CloudFront.
- Data: a small shop's catalogue. The 30 products are sample data, not a limit, but even 1,000 products and tens of thousands of orders take only a few MB. Photos are in S3, not the database.
- Every always-on instance is paid every hour: at least 2 app + 2 DB (§7, §8). The later Savings Plan commits to this size.

#### Measured (local run, 2026-12-01)

The real store code, gunicorn with 2 workers (as in the README), on a laptop Intel i5 with SQLite standing in for MySQL. 3,000 requests spread over the home page, product pages, a category and the cart.

| Measured | Result |
|---|---|
| Memory of the whole app (gunicorn master + 2 workers), under load | **~104 MB** (~38 MB per worker) |
| CPU per request | **~2 ms** |

#### Why micro is enough

- **App memory:** 104 MB of 1 GB leaves ~900 MB for the OS, nginx and Beanstalk's helper programs. Doubling the workers adds ~76 MB. *Not measured: what the OS and Beanstalk's helpers use. Check on a real server (`free -m`).*
- **App CPU:** t4g.micro = 2 vCPU at a **10% baseline each** (verified) = 200 ms of CPU per second, indefinitely at no extra cost. **Assumption:** Graviton + real MySQL over the network is 3× slower than the laptop, so ~6 ms/request. Sustained capacity ≈ **33 requests/s per server**, plus short bursts up to 2 full vCPUs. The peak is ~0.85 requests/s per server, **about 40× below baseline**.
- **Database:** the data fits in memory many times over. Connections: 5 servers × 2 workers = **10 of ~60** (verified, §8). The queries are simple reads on small tables. *Not measured on real MySQL.*
- **Burstable charges:** EC2 and RDS T-instances run in **Unlimited mode by default** (verified). CPU above baseline averaged over a day is charged: **$0.04/vCPU-hour (EC2 T4g), $0.075 (RDS)**. At 40× below baseline this only happens if something is wrong (a bot flood or a bug), which the spending alert covers.

#### Why micro over small

Small doubles the always-on cost (×2 again for the Multi-AZ DB) for memory and CPU the measurements say aren't needed. If the load test or real Ramadan data show otherwise, the size is a setting change.

#### Why t4g over t3

- **Same size, lower price** on every always-on instance, every hour. *Exact gap to confirm in the Pricing Calculator.*
- **The risk is outside our code** (we can't rewrite the store), in two places:
  - **Platform:** RDS **db.t4g.micro supports MySQL 8.0 and 8.4.** Beanstalk **supports arm64 (Graviton) instances**, but its Graviton note names Amazon Linux 2 only. *Python on Amazon Linux 2023 + arm64 isn't explicitly confirmed.*
  - **Dependencies:** Flask, PyMySQL and gunicorn are pure Python. `cryptography` has compiled parts and needs an ARM build. *Likely available, unconfirmed.*
- **What makes the risk acceptable is the fallback:** t3.micro is the same size (2 vCPU, 1 GB, 10% baseline, verified). Phase 2 plan: deploy on t4g first; if it fails, switch to t3 within minutes.

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Size for 30 products" | 30 is sample data. The real argument is that data stays a few MB for any small shop and photos aren't in the database. Server size depends on requests per second, not product count. |
| "No compatibility concern if we program it correctly" | We don't write or change the code. The risk is in the platform and compiled dependencies. The fallback to t3 is what makes it safe. |

#### Still open

- Measure memory left on a real t4g.micro with Beanstalk (`free -m`).
- Replace the 3× assumption with the load test (stretch goal #3).
- Confirm Beanstalk Python on AL2023 runs on arm64, and that `cryptography` installs, with a test deploy.
- t4g vs t3 prices for our Region in the Pricing Calculator.

### 13. How the app runs: gunicorn via a Procfile, 5 workers, 1 thread each (chosen)

**Decision:** The store runs under **gunicorn**, started by a **Procfile** in the deploy bundle:
`web: gunicorn --bind :8000 --workers 5 app:app` (one thread per worker, gunicorn's default sync worker). Beanstalk's nginx stays in front (default).

#### Facts that shaped it

- The README runs `gunicorn -w 2 -b 0.0.0.0:8000 app:app` and calls it the production server. gunicorn is already in `requirements.txt`.
- Beanstalk's Python platform uses gunicorn by default, with nginx in front by default (AWS docs, verified). The docs **don't state the default worker count**, and the store's entry point is `app.py` / `app`, not `application.py`.
- A Procfile overrides Beanstalk's `aws:elasticbeanstalk:container:python` settings (AWS docs, verified).
- The store opens **one DB connection per request** and closes it at the end of the request (`get_db` / `teardown_appcontext` in `app.py`).
- Measured (§10 sizing): ~38 MB per worker, ~2 ms CPU per request. t4g.micro = 2 vCPU at 10% baseline, 1 GB.

#### Why a Procfile over Beanstalk settings (A)

1. **Same command as the README.** Khalid can run the exact production command locally to test a change before deploying.
2. **No hidden defaults.** Every setting is written down. Nothing changes silently when AWS updates the platform.
3. **Every gunicorn option is available** (timeout, logging, …), not just processes and threads.

Cost: one small file in the bundle. This is configuration, so it's allowed. *(Final wording for the judges still to come: one sentence that covers all three.)*

#### Why 5 workers (B)

- **Starting point:** gunicorn's own recommendation, (2 × cores) + 1 = 5 for 2 vCPUs.
- **Checked against our limits:**

| Limit | With 5 workers |
|---|---|
| Memory | 5 × 38 MB ≈ 190 MB of 1 GB |
| DB connections | 5 workers × max 5 servers = 25 of ~60 (room for extra servers during a deploy) |
| CPU | Idle workers use almost no CPU, so the unused ones cost nothing |

- **What they buy:** one slow request, or a worker being restarted, doesn't make the other requests wait.
- **Why not the README's 2:** the README is a one-machine quick-start where MySQL runs on the same machine (step 1 is `docker compose up` for the database), so workers share it with the database. On AWS, MySQL is on RDS and the app servers only run the store. *(That the README picked 2 for this reason is our reading. It doesn't say why.)*
- **Why not "more is better":** the rule assumes full cores, and ours have a 10% baseline. More workers don't create CPU.

#### Why 1 thread per worker

5 workers already cover far more concurrency than the load needs (peak ≈ 0.85 requests/s per server, ~20 ms each). Threads would add complexity for no gain. It also keeps the connection maths simple: one worker = at most one DB connection.

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Follow the official gunicorn docs because they're the true documentation" | Neither source is written for our servers. What decides it is whose assumptions match, plus checking 5 against our memory and connection limits. |
| "Flask development server" | Single process. The README itself labels gunicorn as the production server. |

#### Downside accepted

During a bot flood, each server can send 5 queries to the database at once instead of 2, so the shared DB is loaded harder. Covered by the max servers (§8) and the spending alert; WAF isn't allowed (§8).

#### Knock-on changes

- §8 and §10 (sizing) used 2 workers per server. With 5: connections = 25 of ~60 at max 5 servers (still fits); memory ≈ 190 MB (still fits).
- Still open: confirm on a real t4g.micro (`free -m`), and with the load test.

### 14. Scaling trigger: average CPU, scale up fast, scale down slow (chosen; ⚠ flagged for revision)

> **⚠ REVISIT:** The metric (CPU) is agreed. The details (bursting and burst charges, why the thresholds are 10% / 4%, flapping, monitoring period) aren't fully understood yet. Go through them again before the slides, and update the thresholds after the load test.

**Decision:** Beanstalk scales on **average CPUUtilization** per server.

| Setting | Value (provisional) |
|---|---|
| Scale up | average CPU > ~10% for 5 min → +1 server |
| Scale down | average CPU < ~4% for 5 min → −1 server |
| Cooldown | 360 s (Beanstalk default) |
| Min / max | 2 / 5 (§8) |

#### Facts that shaped it (verified in the Beanstalk docs)

- Beanstalk uses threshold rules (alarm above / below a value for a duration). The docs don't mention target tracking.
- Default rule: average NetworkOut per server, +1 above 6 MB / −1 below 2 MB over 5 min. Default cooldown 360 s.
- Allowed metrics include CPUUtilization, NetworkIn/Out, RequestCount, Latency, TargetResponseTime, and healthy/unhealthy host counts.
- t4g.micro: 10% CPU baseline per vCPU. Above it, in Unlimited mode (default), extra CPU averaged over a day is charged at ~$0.04/vCPU-hour (§10 sizing).

#### Why CPU: business reasons

1. **It measures the resource that actually runs out** on a small server, whatever the cause (more customers, an expensive page, a bug).
2. **The threshold needs no load test:** the 10% baseline. Above it we pay for burst CPU (~$0.04/vCPU-h), which is more than a whole extra small server (~$0.01/h, *Region price to confirm*). So sustained work above baseline means adding a server is the cheaper option.

#### Why up fast, down slow

- **The two mistakes don't cost the same.** Scaling up too late loses sales (~SAR 375/h at peak). Scaling down too late costs an extra server (~$0.01/h).
- **5 min** is the shortest useful period with free basic monitoring (metrics every 5 min). 1-minute metrics cost extra per server.
- **Scale-down threshold (4%) well below half of 10%,** so removing a server doesn't push the others straight back over the upper threshold (flapping).
- Reaction ≈ 5 min to detect + a few minutes for a server to start ≈ 10 min. That's fine because Ramadan traffic rises over an evening. Predictable peaks are handled by the next item (scheduled capacity).
- At our estimated peak (~40× below baseline) the rule should almost never fire. It covers bugs, bot floods, and traffic far beyond the estimate.

#### Arguments we considered and rejected

| Option | Why not |
|---|---|
| Request count ("peaks show up as requests") | Its threshold needs per-server capacity, which only the load test gives. It's blind to expensive requests or bugs at normal traffic. The load balancer's RequestCount is probably a store-wide total (*aggregation not stated in the docs*), so adding servers wouldn't lower it and scaling could climb to the max. |
| NetworkOut (default) | Photos come from CloudFront/S3, so servers send only small HTML pages. Bytes sent don't track how busy a server is. |
| Latency / response time | It rises for reasons more servers can't fix (a slow database), so it could add servers that don't help. |

#### Still open

- Load test: does 10% match the point where a server starts to slow down? Adjust the thresholds.
- Confirm prices (burst vs an extra server) for our Region.
- Whether a deploy's extra servers count toward the maximum (also open in §8).

### 15. Ramadan capacity: react to load only, no scheduled capacity (chosen)

**Decision:** No scheduled scaling action for Ramadan. The CPU rule (§14) adds and removes servers on its own, between min 2 and max 5 (§8).

#### Facts that shaped it

- Must-have #3: *"During a peak (10x normal visitors), capacity is added automatically, and removed again afterwards so the shop stops paying for it."* React-only meets it.
- Beanstalk supports scheduled actions (min/max/desired at set times, one-off or cron in UTC; verified). Ramadan moves ~11 days earlier each year.
- Estimated peak ≈ 1.7 requests/s for the whole store, ~1 server's worth. We always run 2 (§8). The CPU rule reacts in ~10 min (§14).
- Customers: local pilgrims plus repeat buyers in Indonesia, Egypt and Turkey, spread across ~5 h of time zones.

#### Why react-only: business reasons

1. **A scheduled server would add nothing.** The 2 always-on servers already exceed the estimated peak.
2. **No yearly chore with a silent failure.** A schedule would need re-dating every year. If Khalid forgets, it fires on the wrong dates or not at all, with no warning.
3. **The 10-minute lag is harmless.** Ramadan traffic rises over an evening, not in a single moment like a flash sale, and customers in several countries spread it further.

#### If the estimate is wrong

At 10× the estimate (~17 requests/s), the 2 servers still cope (~33 requests/s each at baseline, §10). Beyond that, the CPU rule adds servers in ~10 min, up to the max of 5. *The max is only the ceiling: it's the CPU rule that adds the capacity.*

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Scheduling wastes resources" | Wrong size: one extra server for the last 10 nights ≈ $2–3, versus ~SAR 375/h of peak sales. The real objection is that it adds nothing and needs yearly upkeep. |
| "It's not in the requirements" | That makes skipping it allowed, not better. It's not a reason to give the client. |
| "It holds because the max is 5" | The max is a ceiling, not what adds servers. What holds is the 2-server floor plus the CPU rule's reaction. |
| Scheduled extra capacity (for) | Removes the ~10-min lag at the most valuable time of year. Not needed given the gradual ramp and the floor of 2. Revisit if real Ramadan data shows sudden spikes. |

#### Still open

- Check against real Ramadan 2027 data (CloudWatch): did traffic ramp gradually, and did the CPU rule react in time?

### 16. Subnet layout: load balancer and app servers in public subnets, database in private subnets (chosen)

**Decision:** In each of the 3 AZs (§6):
- a **public subnet** for the load balancer and the app servers. The servers get public IPs, and their security group accepts traffic only from the load balancer.
- a **private subnet** for RDS (primary + standby). No route to or from the internet.

This also settles *"how do private servers reach the internet"*: the app servers aren't private, so they reach AWS services (Parameter Store, CloudWatch, Beanstalk, Session Manager) and PyPI through the internet gateway, at no extra cost. The database needs no way out because RDS is managed. Resolves the §11 revisit note.

#### Facts that shaped it

- Must-have #6: *"The database cannot be reached from the internet and only the store can talk to it. No server is open to remote login from anywhere."* A private DB subnet plus security groups meets it. App servers in public subnets with locked security groups and no SSH keys (§11) meet it too.
- Inside a VPC, every subnet can reach every other subnet (built-in local route). Security groups, not subnets, decide who may connect.
- Private app servers would still need a way out (deploys, logs, health reports, Parameter Store, Session Manager). Rough options (us-east-1, *to confirm*):
  - NAT gateway: ~$33/month each, ~$66–99 for one per AZ
  - one shared NAT: ~$33/month, but loses outbound if its AZ fails
  - NAT instance: a few $/month, but needs patching and is a single point of failure
  - VPC endpoints: ~$7/month per service per AZ, and no internet, so `pip install` fails unless packages are bundled
- Public app servers: a public IPv4 each, ~$3.6/month (*to confirm*).
- Rough always-on cost of everything else: ~$55/month (*to confirm in the calculator*).

#### Why public app servers: business reasons

1. **Every way out for private servers either doubles the bill (NAT gateways) or adds upkeep and a new point of failure (NAT instance, endpoints),** for a small shop's store.
2. **The gain is narrow.** Private only helps on the day a security group rule is changed by mistake. On every other day both layouts block the same traffic. And private + NAT doesn't restrict outbound traffic either.
3. **That mistake is unlikely here.** Beanstalk creates and manages the servers' security groups. No SSH keys exist (§11).
4. **The servers hold no data.** DB is private, photos are in S3, and secrets are in Parameter Store. Servers are replaced automatically.

#### Residual risk (state it openly)

- **One wrong security group rule exposes the servers directly.** Impact of a direct hit: the store is reached without CloudFront/HTTPS. SSH still needs a key that doesn't exist.
- **If a server were broken into** through a software flaw, it could read the DB password from Parameter Store and reach the database, which holds customer names, addresses and orders. The DB's own security group (app servers only) and its private subnet still block everyone else.
- Real-world upgrade if the shop grows: private app servers + NAT gateway(s), plus WAF (not allowed here, §8).

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Private, of course" | Not a reason. Option 1 also meets must-have #6, and private has a monthly cost. |
| "DB shares the app's private subnet so the app can reach it" | Subnets don't control access: every subnet in a VPC can reach every other one. Security groups do. |
| "If the security group is right, public is as safe" (alone) | Layered security exists *because* rules get changed by mistake. The full argument is cost vs a narrow gain, plus Beanstalk managing the groups. |
| "Private doubles the cost" (alone) | Only true for NAT gateways. The cheap ways out (NAT instance, endpoints) cost upkeep and reliability instead of money. |

#### Still open

- Confirm NAT, IPv4 and endpoint prices for our Region.
- Judges may expect private app servers: be ready to give this trade-off in Q&A.
- Build detail: default VPC has no private subnets, so either create our own VPC or add private subnets to it.

### 17. Security group rules (chosen)

**Decision:**

| Resource | Inbound | Outbound |
|---|---|---|
| Load balancer | port 80, **only from CloudFront's AWS-managed address list** (`com.amazonaws.global.cloudfront.origin-facing`), **plus** the secret-header check (§4) | default (all) |
| App servers | port 80 (nginx), **only from the load balancer's security group**. No port 22. | default (all) |
| Database | port 3306, **only from the app servers' security group** | default (all) |

**Human access to the database** (one-off load in §3, rare checks): **through Session Manager on an app server** (§11), running `load_data.py` / `mysql` from there. No extra rule, and the DB is never made public.

Rules reference *security groups*, not IP addresses, so they keep working as Auto Scaling adds and replaces servers.

#### 1. Load balancer: address list + header (1b) over header only (1a)

- **What the list adds:** traffic not from CloudFront (scans, floods aimed at the load balancer's address) is dropped by the security group **before** reaching the load balancer, so it isn't billed as load balancer usage (§8). With the header alone, the load balancer still receives and rejects each such request.
- **Why the header is still needed:** the list covers *all* CloudFront distributions, including other people's. Anyone could point their own distribution at our load balancer. The list stops direct traffic, and the header stops other CloudFront distributions.
- Rejected reason: *"for HTTPS"*. The header already ensures only CloudFront traffic is served. The list is about where other traffic is stopped.
- *To confirm at build:* how many security group rule slots the managed list uses.

#### 2. Outbound: default, all allowed (2a)

- **Restricting would block little:** servers must reach HTTPS 443 anywhere (AWS service addresses and PyPI are public and change), and a broken-into server could send data out over 443 too.
- **Restricting risks breaking deploys** whenever a new address or service is needed.
- Security groups automatically allow replies to accepted requests, so outbound rules never affect serving customers.
- Rejected reason alone: *"don't overcomplicate"*. The real reason is the near-zero gain.

#### 3. Human DB access: Session Manager (3a) over a temporary public rule (3b)

1. **3b needs a public database for that window:** RDS must sit in public subnets to be publicly accessible. That contradicts §16 and breaks must-have #6 while open, and "temporary" relies on someone remembering to close it.
2. **3a needs nothing new:** Session Manager is already on (§11). `load_data.py` uses PyMySQL, already installed with the app, and reads the same settings the app has on the server.
3. **It's rare:** the load happens once at cutover. After that, Khalid uses the store's admin page.

**Caveat:** the load runs on a server that also serves customers. If Auto Scaling replaces it mid-load, the session ends. So run it once, in the cutover window, and verify the counts afterwards (30 products, 60 orders).

### 18. App installation: plain source bundle, every package pinned (chosen)

**Decision:** Deploy a **plain source bundle** (store files + Procfile §13 + Beanstalk config). Beanstalk installs packages from PyPI on each new server. `requirements.txt` pins **every** package, including indirect ones (Werkzeug, Jinja2, cffi, …), generated once with `pip freeze` and regenerated only when a package is deliberately upgraded.

#### Facts that shaped it

- `requirements.txt` pins 4 packages (Flask, PyMySQL, cryptography, gunicorn), but not the packages they pull in.
- Every new server installs packages at launch: at deploys, scale-ups (§14) and replacements. Since §16, servers reach PyPI.
- `cryptography` contains compiled code, so its files differ by processor (ARM for t4g, x86 for the t3 fallback, §10).

#### Why plain bundle + full pinning: business reasons

1. **No manual step on each deploy for Khalid.** Nothing to forget, and no processor-specific flags to get wrong.
2. **Same package versions on every server,** thanks to full pinning, without option 2's build step.
3. **The remaining risk is small:** PyPI must be down at the exact moment a server launches. Both are rare, and a failed launch is retried.

#### Options rejected

| Option | Why not |
|---|---|
| 1 without full pinning | Servers launched at different times can get different versions of indirect packages. Usually harmless, occasionally breaking. |
| 2. Packages inside the zip | Removes the PyPI dependency, but adds a manual step on every deploy that must download Linux-ARM files (not the build PC's own). A forgotten or wrong step makes new servers fail to start exactly when scaling or replacement happens. Needs extra lines in `requirements.txt` and changes again for the t3 fallback. |
| 3. Custom server image (AMI) | Brings back OS patching (undoes the reason for Replatform, §10 7 Rs): the image is frozen and must be rebuilt for every security update and package change. One image per processor type (breaks the one-setting t3 fallback, §10 sizing). Must be copied to the DR Region (§9). Saves only ~tens of seconds per launch (*not measured*). |

#### Still open

- Generate the full pinned list on the target platform (Linux, Python version of the Beanstalk platform) and check that it installs on t4g.

### 19. Secrets: Parameter Store (SecureString), referenced by Beanstalk (chosen)

**Decision:** `SECRET_KEY`, `DB_PASSWORD` and `ADMIN_PASSWORD` (protects `/admin/orders`, `app.py:50`; added 2026-12-02, same reasoning) are stored as **SecureString parameters in Parameter Store**. Beanstalk's environment secrets reference them by address, and each server receives them as environment variables when it starts. Non-secret settings (`DB_HOST`, `DB_USER`, `DB_NAME`, `IMAGE_BASE_URL`, `DB_SSL_CA`) stay as plain Beanstalk environment properties. The servers' IAM role may read **only these three parameters**.

#### Facts that shaped it (verified in the Beanstalk docs unless marked)

- The store reads every setting from environment variables, and we can't change the code. `SECRET_KEY` must be identical on all servers, or carts are lost when a customer is sent to another server.
- Must-have #6: no passwords in code. Secrets Manager isn't allowed; Parameter Store is.
- Beanstalk can fill an environment variable from a Parameter Store parameter **at server start** (platform versions since March 2025). Values aren't refreshed afterwards: a change needs an app restart, and until then servers can hold different values.
- The instance role needs `ssm:GetParameter` (plus `kms:Decrypt` only with a customer-managed key; we use AWS's default key).
- The console doesn't check that the parameter exists or that the permission is granted.
- *Believed, not re-checked:* standard parameters and the default encryption key are free. *Unconfirmed:* plain Beanstalk properties appear readable on the console's settings page.

#### Why Parameter Store: business reason

**Khalid isn't trained in security, so we remove the ways a secret leaks by accident:**
- it isn't on the Beanstalk settings page he uses often (screenshots, screen shares, demos)
- it isn't in saved configurations, deploy zips or git, so it can't be copied along with them
- reading it is a separate, deliberate action, under its own IAM permission

Option 2 doesn't stop Khalid himself from reading it: he's the admin. It removes the accidental routes. It also lets a future helper or contractor manage the store without being able to read the secrets.

#### Costs accepted

- One-time setup on build day: two parameters + the IAM permission.
- **Silent failure if misconfigured:** a server starts without the values. An empty DB password means every page errors; a missing `SECRET_KEY` only produces a log warning (random key, carts lost between servers). *Check after the first deploy: pages load, and no "SECRET_KEY is not set" warning in the logs.*
- Parameters belong to one Region: add "recreate the 2 parameters" to the DR guide (§9).

#### Rejected

| Option / argument | Why not |
|---|---|
| Plain Beanstalk environment properties | Simplest, and meets must-have #6 on paper. But the password sits readable in the configuration Khalid works in, and travels with saved configs or config files in the zip/git. |
| "Option 2 is more secure" (alone) | Against whom? With one admin, nobody is kept out. The real gain is removing accidental leak paths. |

#### Same in both options

Changing a secret = update the value, then restart the app servers. Changing the DB password must be coordinated with RDS: old servers fail on new connections until restarted. Changing `SECRET_KEY` logs out all carts.

### 20. Load balancer health check: shallow `/health`, plus alarms (chosen)

**Decision:** The load balancer checks **`/health`**, which answers "ok" whenever the app process runs, without touching the database. Auto Scaling uses the load balancer's result (§1), so a server whose app process is dead is removed and replaced. Database problems and servers that can't reach the database are covered by **CloudWatch alarms** (Operations item), not by the health check.

#### Facts that shaped it

- `/health` in `app.py` never contacts the database. Every other store page runs a query. We can't add routes.
- An unhealthy server stops receiving customers and is replaced by Auto Scaling (a few minutes). If **all** servers are unhealthy, the load balancer sends to all of them anyway.
- Multi-AZ failover (§7) makes the database unreachable for ~1–2 min, then fixes itself.

#### The two failures

| | a. database down (all servers affected) | b. one server can't reach the DB (others fine) |
|---|---|---|
| **Shallow (chosen)** | Servers stay "healthy". Errors for ~1–2 min. Multi-AZ fixes it, and the store works again immediately. | The server stays "healthy", so its share of customers gets errors until Khalid, alerted by an alarm, terminates it or fixes the setting. |
| **Deep (`/`)** | All servers unhealthy, so Auto Scaling replaces all of them. The DB recovers while servers are still restarting, so the outage gets longer. | Removed and replaced automatically. |

#### Why shallow: business reasons

1. **It never makes a database outage worse.** A database outage can happen at any time, including a Ramadan night with nobody watching. Deep would turn a 2-minute failover into a longer outage of the whole store.
2. **Deep's gain in b is small:**
   - b mostly happens at deploy or config-change time (wrong password, bad setting), when someone is already watching (see the post-deploy check in §19).
   - When the cause is shared (a wrong stored parameter), replacement doesn't fix it: the new server starts broken too.
3. **What the health check is for:** telling a broken *server* apart from working ones. A database problem isn't a server problem, and no action on servers fixes it. Database health belongs to alarms + Multi-AZ.

#### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Every page needs the DB, so the health check must check the DB" | Customers see errors during a DB outage with either option. The health check can only remove or replace servers, and neither helps when the DB is down. |
| "Deep, with a longer failure threshold so short blips don't trigger replacement" | Narrows the problem but doesn't remove it: any DB outage longer than the threshold still causes mass replacement, and a longer threshold also slows the detection of b. |

#### Requirement created for Operations

- **An alarm on error responses (5xx) is required.** It's shallow's cover for situation b.
- An alarm on the database's state, so Khalid knows a failover happened.

#### Still open

- Health check interval and thresholds (Beanstalk/load balancer defaults vs our values), set at build.

### 21. Backup retention: 35 days (chosen)

**Decision:** RDS automated backups kept for **35 days** (the maximum RDS allows). Point-in-time restore to any second in that window.

#### Facts

- Must-have #5: daily backups, no human action, restore to an earlier point in time. RDS automated backups do this: daily backup + change logs.
- Retention: 1–35 days. 35 is AWS's limit. Older states need manual snapshots (kept until deleted).
- The live database keeps all orders forever. Retention only decides how far back the database can be rebuilt **as it was**, to recover data damaged or deleted by mistake. A restore creates a new database; nothing is overwritten.
- Cost: ~nothing for any value, because the data is a few MB (*free allowance to confirm in the calculator*).

#### Why 35: business reason

The window must cover the **longest gap between a data mistake and someone noticing it**. In this business, that's an order deleted or damaged by mistake that nobody notices until the customer complains the parcel never arrived:
**international shipping (2–4 weeks) + the customer noticing and complaining + the complaint being read** ≈ up to 5 weeks. Since the cost is the same, take the maximum.

#### Accepted gap

A mistake noticed after more than 35 days can't be undone from automated backups. Accepted. If needed later, add manual snapshots (e.g. monthly).

#### Still open

- Retention of the cross-Region backup copy (§9). Same logic, tiny cost; set at build.

### 22. Photos: same names, long CloudFront cache, automatic invalidation by Lambda (chosen; revised 2026-12-02)

**Decision:**
- Photos keep their current names (`acc-001.jpg` …, stored in `products.image`) under `images/` in S3. To replace a photo, Khalid **uploads the new file with the same name**. **No SQL for Khalid.**
- **CloudFront cache: long (1 year). Browser cache: 1 hour.**
- **An S3 upload to `images/` triggers a Lambda** that invalidates that photo in CloudFront. Optionally it confirms to Khalid by SNS.
- **Required: an alarm on Lambda errors** (Operations). Manual invalidation is the fallback.

#### Facts

- The page builds each photo address as `IMAGE_BASE_URL/<name from the database>`. The store has no photo upload and no product admin page, so photos are uploaded to S3 by hand.
- 30 photos, 0.6 MB. Pages aren't cached (§4).
- CloudFront and browsers keep copies by address. A file replaced under the same name shows the old version until the copies expire or are invalidated. Invalidation clears CloudFront only, not browsers.
- First 1,000 invalidation paths a month are free. Lambda's free allowance covers a few runs a month. CloudFront doesn't charge for keeping cached copies.
- CloudFront can evict rarely requested files before their cache time runs out, so a long cache doesn't guarantee a nearby copy.
- S3 event notifications → Lambda → CloudFront invalidation uses only allowed services.

#### How a photo change plays out

Khalid uploads the new `acc-001.jpg` → S3 triggers the Lambda → CloudFront's copy is invalidated within minutes. New visitors see the new photo within minutes; returning visitors within 1 hour (their browser copy). A wrong photo is fixed the same way: upload the right one.

#### Why: business reasons

1. **Should-have #4 (photos load quickly abroad):** with a long cache, each CloudFront location keeps its copy, so far more visitors abroad get photos from nearby. Even a fetch from S3 goes over AWS's own network through CloudFront.
2. **No step for Khalid to forget.** The invalidation is automatic, so a long cache doesn't mean long stale photos.
3. **Changes still show quickly:** minutes for new visitors, at most 1 hour for returning ones.
4. **Costs ~nothing.**

#### What the cache time now means

It's the **worst-case stale time if the Lambda fails and nobody notices**. The Lambda-error alarm is what makes 1 year acceptable: a failure is reported, and Khalid invalidates by hand.

#### Options rejected

| Option | Why not |
|---|---|
| Same names, 1-day cache everywhere | A wrong photo stays visible up to a day, and Khalid can't shorten it for browsers. |
| Same names, 1-hour cache everywhere (chosen first, then revised) | More first fetches from S3 abroad at ~300 visitors/day, which weakens should-have #4. |
| CloudFront 1 day + browser 1 hour + manual invalidation | Good, but relies on Khalid remembering. A forgotten step leaves an old photo up to a day. The Lambda removes the step and allows a longer cache. |
| Long cache + manual invalidation | A forgotten invalidation leaves the old photo for everyone for up to a year. |
| New name per version + database edit | Immediate, but each change needs a hand-written SQL command. A missing `WHERE` breaks every product's photo. |
| "The Lambda makes the change certain" | It can fail (permissions, errors). That's why the error alarm is required. |

#### Scoring note

The Lambda isn't one of the listed should-have/stretch features, so it earns no "extra features" points directly. It counts toward should-have #4 and the architecture score.

#### Still open

- Set at build: S3 objects `Cache-Control: max-age=3600` (browsers); CloudFront cache policy with a long TTL for `/images/*`; S3 event → Lambda; Lambda IAM role allowed only `cloudfront:CreateInvalidation` on our distribution.

### 23. Cutover: minutes of downtime, "we're moving" page, rehearsed beforehand (chosen)

**Decision:**
- **Target downtime: minutes** (~5–15, as estimated in §3), off-season (well before Ramadan and Hajj).
- **During and after the switch, the office PC shows one static page:** "We're moving, back in a few minutes". It's a plain HTML file served by a tiny web server; the store's code is untouched. It stays up until the old address has expired everywhere.
- **The full AWS setup is built and rehearsed days before,** so the day itself only repeats tested steps.

#### Why: business reasons

1. **Minutes is enough.** Lost sales ≈ SAR 30–95 even at peak rate, and much less off-season, which is when we migrate.
2. **The page tells customers to come back,** instead of a "can't connect" error that looks like the shop is gone. It's as safe as stopping the store: no order can land in the old database.
3. **Risk is handled by rehearsal, not by a long window.** Everything except the final load and the address switch is tested before the office PC is touched.

#### Options rejected

| Option | Why not |
|---|---|
| Q1: near zero (office PC forwards requests to AWS) | Needs a proxy on the office PC, set up, tested and kept on until the old address expires everywhere. It saves only a few minutes of downtime. |
| Q1: a planned window of hours | The extra room for checks isn't needed when everything is rehearsed beforehand. Keep it as the fallback if the rehearsal shows problems. |
| Q2: store stopped ("can't connect") | Equally safe, but customers may think the shop is gone. |
| Q2: store left running during the switch | Orders after the export exist only in the old database. Devices with the old address keep sending customers there. Copying orders by hand means colliding order numbers and items sold twice. Gains only a few riyals of sales. |

#### Sequence (derived from §3 and this decision; to review)

**Days before**
1. Build the whole AWS setup. Upload the 30 photos to S3 (`images/`).
2. Lower the store address's DNS TTL (e.g. to a few minutes), at least one old-TTL period before the cutover.
3. **Rehearse:**
   - `mysqldump` the office DB and load the copy into RDS through Session Manager (§17).
   - Through the CloudFront address, test browsing, photos, the cart, placing an order and the admin page.
   - Reload, so the test order disappears. `load_data.py` replaces all tables.

**Cutover day (quiet hour, off-season)**
1. Stop the store on the office PC and start the "we're moving" page. **No more orders on the old side.**
2. `mysqldump` the office DB.
3. Load it into RDS through Session Manager.
4. **Verify:**
   - product and order counts equal the office's
   - pages and photos load
   - admin shows the latest orders
5. Switch the store address to CloudFront.
6. Keep the "we're moving" page up until the old TTL has passed everywhere (plus a margin), then turn the store off for good. **Keep the office database untouched as the rollback copy.**

#### Rollback rule

- **Check fails before step 5:** restart the office store. Nothing is lost, and we try again another day.
- **Problem after step 5:** point the address back to the office and restart its store. Any orders taken on AWS in the meantime (a handful) are copied back by hand.

#### Still open

- **The real switch needs the client's domain on CloudFront,** which requires a certificate for that domain (no ACM in the sandbox). In the hackathon we use the `*.cloudfront.net` address (§4). For the real client, check how the certificate is provided (CloudFront supports ACM or IAM-uploaded certificates; *to verify*).

### 24. Alerts: what fires and who gets it (chosen)

**Decision:** All alerts are emails through SNS. Two lists: **Khalid** (technical) and **Abu Khalid + Khalid** (business emergencies).

| Alert | Fires when | Khalid | Abu Khalid |
|---|---|---|---|
| **Store down** | healthy servers behind the load balancer = 0 | ✔ | ✔ |
| Beanstalk environment health | environment turns red (Severe/Degraded) | ✔ | |
| Error pages | many 5xx responses (§20: covers one server unable to reach the DB) | ✔ | |
| Database event | RDS failover / unavailable (§20) | ✔ | |
| Photo Lambda failing | Lambda errors (§22) | ✔ | |
| **Spending** | AWS Budgets limit passed (limit: Cost section) | ✔ | ✔ |

#### Why: business reasons

1. **"Store down" = all servers unhealthy.** A single failure is repaired by Auto Scaling on its own. If every server is unhealthy, nothing automatic can fix it, so a human must act.
2. **Beanstalk's health signal goes to Khalid only.** It combines several signals but can turn red during deploys. Khalid is usually the one deploying, so he expects it. Abu Khalid would get a false emergency on every deploy and learn to ignore alerts. *No documented way to exclude deploys was found, so it's all-or-nothing.*
3. **Abu Khalid gets the store-down alert as the backup.** It's an extreme emergency. If Khalid is unavailable (sick, travelling), Abu Khalid can call the trusted person Khalid named in advance. → *Hand-over item: Khalid names that person and writes down their contact.*
4. **Abu Khalid gets the spending alert** because he runs the business and decides whether spending is acceptable. Khalid gets it too: a sudden jump can mean a bot flood or a bug (§8), which he must act on.
5. **Technical alerts go to Khalid only,** so the owner isn't bothered with things he can't act on.

#### Rejected

| Option / argument | Why not |
|---|---|
| "Beanstalk health is obvious" | Not a reason, and it causes false alarms during deploys. |
| Everything to Khalid only | No backup if Khalid is unavailable during an outage. The owner wouldn't see spending. |
| Everything to both | Floods Abu Khalid with alerts he can't act on, including false ones during deploys. |

#### Still open

- Thresholds at build: 5xx count/period, budget limit (Cost section).
- Khalid names the trusted contact for Abu Khalid.

### 25. What goes into the cost comparison (chosen)

**Today's yearly cost (from the brief) vs what moving to AWS removes:**

| Item | Today / year | In the comparison | Why |
|---|---|---|---|
| Server PC (SAR 4,500 every 3 years) | SAR 1,500 | **Saving** | It only ran the store, so it goes away. Khalid already has his own computer to work on AWS. |
| Electricity for the PC | SAR 480 | **Saving** | Goes away with the PC. |
| Internet line | SAR 4,200 | **Left out of both sides** | The shop still needs it (not only for the PC). Counting it would overstate the saving. |
| Khalid's maintenance time | SAR 6,000 (10 h/month × SAR 50) | **~1–2 h/month on AWS** ≈ SAR 600–1,200 | Estimate below. *Accepted provisionally.* |
| AWS bill | — | **From the Pricing Calculator** | Always-on part vs parts that scale with demand; On-Demand vs commitment (should-have #2). |

**Khalid's time on AWS (provisional estimate):**

| Task | How often | Time |
|---|---|---|
| Alerts and the monthly bill | monthly | ~30 min |
| Deploys, photo changes | a few per year | ~1 h each |
| DR rehearsal (§9) | yearly | ~4 h |
| Rare incidents | 1–2 per year | ~2 h each |

**Downtime: shown as a risk with a price, not as a saving.**
- We don't claim "we saved you SAR 18,000". We show the **cost of downtime: ~SAR 375/hour at peak** (last Ramadan: 2 days ≈ SAR 18,000).
- Then we list what the AWS design removes, each with its riyal value:
  - a power cut or PC failure in the office no longer stops the store (worth up to SAR 18,000 per incident)
  - a failed server is replaced in minutes (a few riyals instead of thousands)
  - a data-centre failure is survived (Multi-AZ, §7)
  - the database is backed up daily, automatically, with 35-day point-in-time restore (§21), instead of a weekly USB copy "when Khalid remembers"

#### Rejected

| Argument | Why not |
|---|---|
| Count the internet line as a saving | The shop still uses it. A judge could catch the inflated saving. |
| Khalid's time drops to zero ("he might never check") | Contradicts the alerts (§24), the yearly DR rehearsal (§9), deploys and photo changes. |
| "We saved you SAR 18,000" | The outage happened once. It's a risk removed, not a yearly saving. |

#### Still open (needs the Pricing Calculator; Region not yet given by the organizers)

- AWS yearly total: always-on vs demand-driven parts; On-Demand vs 1-year commitment (EC2 Savings Plan; RDS discounted through Reserved Instances, *to verify*; price a base plan + a possible second plan, check each plan's term).
- Spending limit for the Budgets alert = expected monthly bill + margin.
- Confirm max 5 servers: worst case, 5 servers for a month.

---

## Appendix B: official problem statement, English version (text extracted from the PDF)

```text
Hackathon Brief: Dar Al-Oud Store Cloud
Migration
Manara Cloud Computing Hackathon

How the hackathon works
The hackathon runs in two phases. In Phase 1 you design your solution and pitch it online. In Phase 2 you
build it on AWS and defend it in front of the judges.
Phase                       Format                    What you deliver          Deadline
Phase 1: Design and pitch Online                      A 10-slide deck (PDF or 4 December 2026, 11:59
                                                      PPT) and a pitch video of PM Saudi Arabia time
                                                      up to 5 minutes
Phase 2: Build and          In person, about 6 hours The store running on       15:30 on build day
judging day                 of build time             AWS, a live demo with a
                                                      failure test, and the
                                                      build-day deliverables
The scenario, the starter kit and the service menu below apply to both phases. Plan in Phase 1 what you
will build in Phase 2.

The scenario
Dar Al-Oud (a fictional business) is a family shop near Al-Masjid an-Nabawi in Madinah that sells oud,
perfume and dates. Visitors buy gifts in the shop, then order more online after they fly home.
The whole online store runs on one desktop PC in the back office. Last Ramadan, a power cut took the
store offline for two days during the busiest nights of the year, and the family estimates they lost about
SAR 18,000 in sales. The owner wants to move the store to the cloud before next season, but he needs
to be convinced it is worth the money.

Who you are building for
Persona                             Situation                          What they need
Abu Khalid, 52, the owner           Not technical; decides based on    A clear business case: what AWS
                                    cost and risk                      costs per year compared to today,
                                                                       and what risk it removes
Khalid, 24, his nephew              Computer science student who       A setup he can run without staying
                                    maintains the PC part-time         up at night, with backups that
                                                                       happen automatically
Customers abroad                    Pilgrims back in Indonesia, Egypt, A store that is always up and loads
                                    Turkey and elsewhere, ordering at quickly, especially during Ramadan
                                    any hour                           and Hajj

The challenge
Migrate Dar Al-Oud's online store from the office PC to AWS, so it keeps selling through failures and
seasonal peaks, and convince the owner it is worth paying for.
You get the store's existing code, database and product photos (see Starter kit). You do not need to write
a new store; your job is to choose how it should run on AWS, move it there, and defend those choices
with numbers.

Starter kit
The store app. Your organizers will share a repo containing:
   ● The store: a small Python (Flask) web app with a product list, cart and checkout
   ● store.sql: the MySQL database with 30 products and past orders
   ● load_data.py: loads store.sql into a new, empty database
   ● images/: 30 product photos
   ● A README explaining how to run it locally. Database connection and the photo location are set
       through environment variables, so you can point them anywhere without changing the code.
Today's setup (fictional figures for this exercise; use them in your business case)
Item                                                     Today
Server                                                   One desktop PC in the back office runs the app, the
                                                         database and the photos
PC cost                                                  SAR 4,500, replaced every 3 years
Internet line                                            SAR 350 per month
Electricity for the PC, running 24/7                     About SAR 40 per month
Khalid's maintenance time                                About 10 hours per month, valued at SAR 50 per
                                                         hour
Backups                                                  Copied to a USB drive weekly, when Khalid
                                                         remembers
Normal traffic                                           About 300 visitors per day
Peak traffic                                             About 3,000 visitors per day in the last 10 nights of
                                                         Ramadan
Last outage                                              2 days during Ramadan after a power cut, about
                                                         SAR 18,000 in lost sales
General references (the same material covered in your mentor sessions)
   ● AWS Well-Architected Framework
   ● AWS Architecture Center
   ● AWS Documentation
   ● AWS Pricing Calculator

Service menu and rules
Design with these services in Phase 1 and build with them in Phase 2. Every service below is enabled in
your sandbox account; anything else is blocked. Not every service is a good fit for this problem. Picking
the right ones, and explaining why you rejected the others, is part of your score.
Category                                             Services available
Compute                                              Amazon EC2, EC2 Auto Scaling, AWS Elastic
                                                     Beanstalk, Amazon Lightsail, AWS Lambda
Networking                                           Amazon VPC (subnets, security groups), Elastic Load
                                                    Balancing, Amazon CloudFront
Storage                                             Amazon S3, Amazon EBS, Amazon EFS
Databases                                           Amazon RDS (MySQL), Amazon DynamoDB
Migration                                           AWS Database Migration Service (DMS); AWS
                                                    Snowball (for discussion only, cannot be ordered)
Security and identity                               AWS IAM, AWS Systems Manager (Session Manager,
                                                    Parameter Store)
Monitoring and alerts                               Amazon CloudWatch, Amazon SNS
Cost                                                AWS Pricing Calculator, AWS Budgets, AWS Cost
                                                    Explorer
Generative AI (optional bonus only)                 Amazon Bedrock
Rules
  ● Work only in the Region your organizers assign. Only small instance sizes are allowed.
  ● Never put AWS access keys in your code or in GitHub.
  ● You may change the store's configuration and deployment, but not rewrite the store itself.
  ● Teams of 3 to 4. Mentors ask questions and point you in a direction; they do not design or build
      your solution.
  ● Hint cards (Phase 2): stuck for more than 20 minutes? Ask a mentor for a hint card. Each card you
      take costs 2 points.

Phase 1: Design and pitch (online)
Submit two things by 4 December 2026 at 11:59 PM Saudi Arabia time: a slide deck and a pitch video.
Nothing needs to be deployed on AWS yet. Phase 1 is about the problem, your design and your business
case.

Slide deck (PDF or PPT, 10 slides)
  1. Team and project. Project name and a catchy tagline; team name and member names; hackathon
      name and date; one visual that captures your concept.
  2. Problem definition. Dar Al-Oud's problem in its local context; who is affected and the scale of
      impact; current pain points with concrete figures from the Starter kit; why staying on the office
      PC, or a quick fix such as a second PC, does not solve it.
  3. Solution overview. Your proposed AWS setup and how it addresses each Must-have (see Phase 2);
      why it fits the local context, such as Ramadan and Hajj peaks and customers abroad; your value
      proposition in one clear sentence; a diagram of the solution.
  4. Meet your customer. One persona (for example Abu Khalid, Khalid or a customer abroad) with
      name, role and an illustration; their current workflow or typical day; the pain points at each step;
      their goals and what success looks like; a journey map: Before (today) → During (the migration)
      → After (the outcome).
  5. Migration and resilience plan. Which of the 7 migration strategies ("7 Rs") you will follow and
      why; how the store will survive a server failure, a data center failure and a 10x peak; how the
      database and photos will move to AWS; how backups will work.
      Optional GenAI bonus: an idea for using Amazon Bedrock to help the shop, such as product
      descriptions in customers' own languages. Say which model you would use, why, and what the
      customer experiences. This is not required to score full marks.
  6. AWS architecture. An architecture diagram using services from the service menu; how each
      service contributes; why you chose it, and one alternative you rejected for each key choice.
  7. Business case. Yearly cost today compared with your AWS estimate from the AWS Pricing
      Calculator; which parts run all year and which scale with demand; the cost of downtime; at least
      two pricing options for the always-on part (for example On-Demand vs. a 1-year Savings Plan).
  8. Alignment with Saudi Vision 2030. The pillar or pillars your solution supports (Thriving Economy,
      Vibrant Society, Ambitious Nation); how it contributes to goals such as digital transformation of
      small businesses and the experience of pilgrims and visitors; how scaling the approach to other
      small businesses could build local technical skills and jobs.
  9. Impact and results. Expected impact for the shop and its customers; measurable outcomes (for
      example uptime, recovery time, yearly cost, page load time); how the approach could scale to
      other businesses in the region; a realistic adoption path.
  10.Next steps and thank you. What you will build first in Phase 2; additional AWS services you would
      add later; any GenAI ideas (optional); team contact and GitHub repo, if you have one; thanks to
      judges and sponsors.

Pitch video (maximum 5 minutes, strictly enforced)
Upload to YouTube (unlisted or public), Vimeo, Google Drive or Dropbox and submit the shareable link.
There is no live demo in Phase 1; show your design with slides and diagrams.
Part                                Time                              What to cover
1. Introduction                     30 seconds                        Team name and members, project
                                                                      name and tagline, a quick hook:
                                                                      what problem are you solving?
2. Problem and customer             45 seconds                        The problem in its local context,
                                                                      your persona, and why it matters
3. Solution overview                60 seconds                        What your solution does, its key
                                                                      features and your approach
4. Architecture and migration plan 60 seconds                         Your AWS architecture, how it
                                                                      survives failures and peaks, and
                                                                      your optional GenAI idea
5. Live demo (in local              45seconds                         Show your working prototype in
development environment)                                              action
                                                                      Walk through the main user
                                                                      journey
6. Business case and Vision 2030 30 seconds                           Yearly cost today vs. on AWS, and
                                                                      alignment with Vision 2030
7. Impact and closing               30 seconds                        Expected impact, next steps, thank
                                                                      you

Recording guidelines
  ● Record in a quiet place with good lighting, and test your audio and video before the final take. A
     built-in laptop or phone microphone is fine if it is clear.
  ● For screen recording, use OBS Studio, Loom, QuickTime (Mac) or your system's built-in recorder.
  ● Keep edits and transitions simple, add text overlays for key points such as your team name, and
     export in good quality at a reasonable file size. Background music is optional; keep it quiet.
Do:
  ● Open with a strong hook in the first 10 seconds
  ● Show your faces in the introduction and closing
  ● Speak clearly and at a moderate pace
  ● Use visuals and diagrams to support your points
  ● End with clear contact information and links
Don't:
  ● Go over 5 minutes (the submission may be disqualified)
  ● Use copyrighted music without permission
  ● Read directly from your slides for the whole video
  ● Give long explanations of what a diagram could show
  ● Apologize for what isn't done; focus on your plan

How to submit
  1. Upload your video. Make sure anyone with the link can view it, and test the link in a private
      browser window.
  2. Submit on the official portal: Here. Enter your team name, team members, project name, video
      link and slide deck.
  3. Check your confirmation. You will receive a confirmation email. If it doesn't arrive within 1 hour,
      contact programs@manara.tech.

Phase 2: Build and judging day (in person)
On build day you have about 6 hours to migrate the store to AWS, then demo it to the judges. A simple
migration that works and is well explained beats an ambitious one that is broken.

Requirements
The requirements describe what the migrated store must do, not how. Choosing the services and
defending your choices is the main part of the challenge. Finish every Must-have before moving on;
Should-haves and Stretch goals earn points only when the Must-haves work.
Must-have
  1. Live on AWS. Customers can browse products and place an order through a public link. All 30
      products and existing orders from the starter database are there.
  2. No single point of failure. If one server, or one whole data center, stops working, the store keeps
      taking orders. You will demo this live by stopping a server.
  3. Ready for Ramadan. During a peak (10x normal visitors), capacity is added automatically, and
      removed again afterwards so the shop stops paying for it.
  4. Nothing lost when a server dies. Any server can be replaced at any time without losing orders or
      product photos.
  5. Automatic backups. The database is backed up every day with no human action, and can be
      restored to an earlier point in time.
  6. Secure by default. The database cannot be reached from the internet, only the store can talk to it,
      no server is open to remote login from anywhere, and no access keys or passwords appear in
      code.
  7. Business case. A yearly cost comparison of today's setup vs. your AWS setup, using the AWS
      Pricing Calculator, plus an architecture diagram and decision record (see Deliverables).
Should-have
   1. The store is served over HTTPS.
   2. Your cost estimate compares two pricing options for the always-on part (for example, On-Demand
       vs. a 1-year Savings Plan).
   3. Khalid gets an email automatically when the store goes down or when spending passes a limit.
   4. Product photos load quickly for customers abroad.
Stretch goals
   1. A migration plan: which of the 7 migration strategies ("7 Rs") you followed, and how you would
       switch customers over with minimal downtime.
   2. A disaster recovery plan: what happens if the whole Region fails, with your target recovery time.
   3. A load test that shows the store adding capacity on its own.
   4. Abu Khalid receives an email for every new order.
   5. Optional GenAI bonus: a separate small tool, for example a Lambda function, that uses Amazon
       Bedrock to write product descriptions in customers' languages and saves them to the database,
       without changing the store's code.

Deliverables
Submission deadline (15:30 on build day): stop building and submit the following.
   ● The live link to the migrated store
   ● Architecture diagram (draw.io or PowerPoint)
   ● Architecture decision record: one row per service you used
   ● Business case: Pricing Calculator link plus a yearly comparison with today's setup
   ● Your deployment scripts or configuration in a GitHub repo or a zip
   ● 3 to 5 presentation slides, written for Abu Khalid, not for engineers. You may update your Phase 1
       slides.
Architecture decision record template. The example row is from a different problem, to show the level
of detail expected.
Need                       Service chosen             Why                        Alternative rejected, and
                                                                                 why
Example: send SMS          Amazon SNS                 Fully managed, pay per An SMS server on EC2:
reminders                                             message                    we would pay for it 24/7
                                                                                 even with no messages




Demo format: 6 minutes + 2 minutes Q&A
  1. The problem and the owner's worry (30 seconds)
  2. Live demo: browse the store and place an order (1 minute)
  3. Failure test: a judge picks one of your servers; you stop it on screen and place another order while
      it is down (1 minute)
  4. Architecture and decisions: how a request flows, and why you chose each service (1.5 minutes)
  5. Business case: yearly cost today vs. on AWS, and the risk removed (1.5 minutes)
  6. Security: who can reach your database, and how backups work (30 seconds)
Expect at least one "Why not X?" question in Q&A. If the live demo fails, a recorded backup video is
accepted, with a small penalty, but the failure test must be live.
Judging rubric (100 points)
Criterion                          Points                              Full marks look like
Architecture choices and           30                                  Every service is justified, real
trade-offs                                                             alternatives were considered, and
                                                                       the design meets "no single point
                                                                       of failure" and "ready for
                                                                       Ramadan"
Working migration                   25                                 All products and orders migrated,
                                                                       store takes orders, and survives
                                                                       the live failure test
Business case and cost              15                                 Honest yearly comparison with
                                                                       today, including the cost of
                                                                       downtime; team can explain what
                                                                       scales and what is always on
Security                            15                                 Database private, least-privilege
                                                                       access, no open remote login, no
                                                                       keys or passwords in code
Extra features                      10                                 Should-have and Stretch goals that
                                                                       work, including the optional GenAI
                                                                       bonus
Presentation and Q&A                5                                  Pitched to a non-technical owner,
                                                                       on time, confident answers to
                                                                       "Why not X?"
Hint cards: minus 2 points each. Tie-breaker: the higher Architecture score wins.
```
