# Decisions log: Dar Al-Oud store migration

Each decision lists what we chose, why, what we rejected, and what's still open. Reasons come from the business first; technical reasons must follow from them, not the other way around.

---

## 1. App hosting: Elastic Beanstalk (chosen) over EC2 + Auto Scaling

**Decision:** Run the Flask store on **AWS Elastic Beanstalk** (Python platform, load-balanced environment, across 2+ AZs).

**Already ruled out before this discussion:** Lightsail (no autoscaling) and Lambda (a poor fit for a normal Flask app).

### The two options

- **A: EC2 + Auto Scaling.** We build each piece by hand: security groups, Launch Template, startup script, target group + load balancer, Auto Scaling Group.
- **B: Elastic Beanstalk.** We upload the app (zip + `Procfile` to run gunicorn), choose settings, and Beanstalk creates the same ASG, load balancer, security groups and Launch Template underneath.

Both run on the same EC2 servers, load balancer and Auto Scaling, so the store's uptime, failure recovery and monthly cost are essentially the same. The difference is how much we build and maintain ourselves.

### Why B: business reasons

1. **Safer updates.** When Khalid ships a code change, Beanstalk's rolling deploys and one-click rollback are built in. With A, a bad update during Ramadan could take the store down unless we design our own update process.
2. **Less that can go wrong.** In A, one mistake in the startup script means new servers boot but serve nothing. That would hit exactly when scaling kicks in under load. B removes most of that hand-built wiring.
3. **Easier for a small, non-expert team.** One environment page shows health, logs and deploys. That suits Abu Khalid and Khalid.
4. **Less to maintain and move.** Changes happen in one place (the environment config), not across five separately built pieces.

### Arguments for A that we considered and rejected

| Argument for A | Why it doesn't hold |
|---|---|
| "No extra layer to maintain" | Having the work done by Beanstalk is less to maintain than doing it by hand. The platform-version risk is minor at this scale. |
| "Beanstalk adds cost surprises" | Everything Beanstalk creates is visible and can be priced in the Pricing Calculator. Nothing is hidden. |
| "With A we can explain recovery timing because we set it" | The client cares about the number ("replaced in X minutes"), not who set it. A known default is a complete answer. |
| "With A the behavior is chosen, with B we inherit defaults" | False difference. Beanstalk lets us set the health check path, interval, thresholds, ASG health check type (ELB) and grace period (console or `.ebextensions`). In B we choose the same values; we just start from working defaults. |
| "Less lock-in with A" | Beanstalk is a normal ASG + ELB under a thin management layer. Changing one config is easier than rebuilding five pieces. |
| "A is more defensible / explainable" | That's not a business reason. The answer to "why A over B?" must be a business gain, and A has none here. |

**Checked and not a concern:** IAM roles. Beanstalk needs a service role and an instance profile. The problem statement says every listed service, including AWS IAM and Elastic Beanstalk, is enabled in the sandbox account.

### Beanstalk defaults we must override

The decision holds only if we change these:

- **Database:** don't let Beanstalk create the database. Its lifecycle would be tied to the app environment, so deleting the environment deletes the data. Use a separate RDS instance.
- **Health check:** point it at `/health`, not `/`, and set the ASG to use load-balancer health checks so dead servers are replaced.
- **Secrets:** don't leave `SECRET_KEY` and the DB password as plain-text environment properties. Prefer Parameter Store, read with the instance role.

### For the presentation and Q&A

Beanstalk doesn't spare us from explaining what's underneath. Judges will ask about the ASG, load balancer, health checks, AZs and recovery time. We present these values (from the checklist) as our choices, set inside Beanstalk.

### When A would be the right choice (general AWS)

If asked "when would you *not* use Beanstalk?":

1. **Non-standard workloads:** background workers, batch jobs, several different processes, or runtimes Beanstalk's platforms don't cover. Beanstalk assumes one web app per environment.
2. **The company already runs infrastructure as code** (Terraform, CloudFormation). A second system that owns resources can conflict with it, and direct edits to the ASG or load balancer can be undone by Beanstalk's next update.
3. **Custom or hardened servers** required by compliance (approved OS image, security agents, patching schedule). Possible in Beanstalk, but against the grain.
4. **Unusual scaling or cost setups:** complex instance mixes, heavy Spot use, shared infrastructure across services.
5. **Platform retirements:** Beanstalk retires platform versions on Amazon's schedule. Some companies want full control over when the OS or runtime changes.
6. **A large ops team** that already builds and runs this setup gains little from Beanstalk's convenience.

The common thread: A wins when the company's needs or existing tools don't fit Beanstalk's model, or when it has the people to use full control. Dar Al-Oud has none of these: one standard web app, no existing infrastructure tooling, no ops team. (Container-heavy companies would usually pick ECS/EKS instead of either, which aren't on our allowed list.)

### Still open (moved to the checklist)

- Secrets storage details. See checklist: "Where are `SECRET_KEY` and the database password stored".
- Instance size, min/max, scaling trigger, health check and gunicorn workers are still chosen by us inside Beanstalk. These are covered by the checklist.

---

## 2. Photos: S3 + CloudFront (chosen)

**Decision:** Store the product photos in **Amazon S3** and serve them through **Amazon CloudFront**. The app points to them with `IMAGE_BASE_URL`, so no code change is needed.

**Ruled out before this discussion:** EBS (tied to one server and one AZ, so photos would be lost or split across servers).

### Facts that shaped it

- 30 photos, about 600 KB in total (600×600 JPEGs).
- The app has no photo upload feature. New photos are added by copying files.
- The app supports two modes without code changes: `IMAGE_BASE_URL` (browser loads photos from a URL, e.g. S3/CloudFront) or `IMAGE_DIR` (app serves photos from a folder, e.g. an EFS mount).
- Requirements: **nothing lost when a server dies** (must-have); **photos load quickly for customers abroad** (should-have).

### 2b. CloudFront: yes

- **It's the only allowed way to make photos fast abroad.** CloudFront caches copies at edge locations near customers in Indonesia, Egypt, Turkey and elsewhere. Without it, every photo comes from the one Region.
- **It takes load off the origin:** most photo requests never reach AWS's Region.
- **The cost is tiny at this size,** most likely inside the free tier.

Note: CloudFront alone doesn't decide S3 vs EFS. It can also sit in front of the load balancer and cache `/images/*` served from EFS. So 2a needs its own reasons.

### 2a. S3 over EFS: business reasons

1. **New servers have nothing extra that can fail.** EFS is a network drive that every new server must mount at boot. That needs a mount target per AZ, a security-group rule for NFS (port 2049) and Beanstalk mount config. If the mount fails, the server starts, `/health` passes, and customers see broken images. This is most likely exactly when servers are being replaced or added: during a failure or a Ramadan spike. With S3 the server never touches photos; the browser loads them from a URL.
2. **Easier for Khalid to add photos.** With S3 he uploads a file in the AWS console. EFS has no console upload: he'd need to reach a server with the folder mounted and copy the file there.
3. **A photo problem can only break photos.** With S3, the store and orders keep working even if photos have an issue (see the health-check point below for why EFS can't promise this).
4. **App servers don't serve photos (minor).** On a cache miss (first request, or an expired copy) CloudFront fetches from the origin. With S3 that's S3 directly. With EFS, CloudFront must go through the load balancer to an app server, which reads the file from EFS. With only 30 photos, misses are rare, so this point is minor.

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "S3 is cheap and durable" (as a reason over EFS) | True, but EFS also keeps copies across AZs, and at 600 KB both cost close to zero. It's not what separates them. |
| "CloudFront requires S3" | False. CloudFront can front the load balancer and cache photos served from EFS. |
| "EFS keeps photos as a folder, like today" | Familiar, but the folder needs mounting on every server, and adding photos becomes harder, not easier, for Khalid. |
| "Fix EFS's silent-failure risk by health-checking a photo" | Pointing the load balancer health check at a photo (e.g. `/images/acc-001.jpg`, config only) would catch a failed mount. But if EFS itself has a problem, **every** server fails the check at once, the load balancer has no healthy servers, and the whole store goes down, including orders, because of photos. That's worse than the problem it fixes. The setup work and the Khalid point also remain. |

### Still open (moved to the checklist)

- **Photo naming and cache settings.** If Khalid replaces a photo under the same file name, CloudFront keeps serving the old one until its cache expires. See checklist: "How are photos stored and named, and what cache settings apply?"
- How CloudFront is used as the entry point for HTTPS is decision #4, not this one.

## 3. Database move: one-off dump and load (chosen) over AWS DMS

**Decision:** Move the data with a **one-off dump and load**: freeze the office store, export with `mysqldump`, load into RDS (`mysql` client or `load_data.py`), verify, switch customers. In the hackathon build, the source is `store.sql`, loaded once with `load_data.py` (it replaces all store tables, so never run it on a live store).

### Facts that shaped it

- 30 products, 60 orders. `store.sql` is 16 KB, so export and load take **seconds**.
- Same engine on both sides (MySQL → RDS MySQL), and it's a one-time move.
- Requirements: all products and existing orders on AWS (must-have); a 7 Rs migration plan with **minimal downtime** (stretch goal).
- Cost of downtime: last Ramadan, 2 days offline cost about SAR 18,000, about **SAR 375/hour** on the busiest nights.

### How DMS actually works (checked against AWS docs)

DMS copies the whole database (full load) while the source stays open, keeps up with every new change (ongoing replication, CDC), and then you close the source **briefly**, let it copy the last few changes, and switch. So **DMS doesn't remove the freeze; it shortens it when copying is slow.**

- Without DMS on a 500 GB database: closed for many hours while copying.
- With DMS: closed for seconds.

AWS's listed uses: near-zero-downtime moves of databases where copying takes long, switching database type (e.g. Oracle → PostgreSQL, "designed for heterogeneous migrations"), and continuous replication. **Our case fits none of these.**

### Why dump and load: business reasons

1. **DMS saves nothing here.** Our copy takes seconds, so the freeze is the same few minutes with or without DMS. Those minutes are spent waiting for customers' devices to pick up the new address, not copying data.
2. **Fewer risks to the office setup.** DMS would need an open path from AWS into the office database (an opened port or a VPN), binary logging set to `ROW` on the office MySQL, and replication permissions. Dump and load needs none of these.
3. **Simpler and familiar.** No extra service to set up and monitor; Khalid already runs `mysqldump` weekly for backups, and `store.sql` + `load_data.py` is exactly this path.

### How minimal downtime is achieved

- **Shorten the store address's DNS TTL a few days before**, so customers' devices pick up the new address in minutes instead of hours. (Assumes the store's domain stays at its current registrar; Route 53 isn't needed for this.)
- **Migrate well before Ramadan and Hajj.** With customers in many time zones, the season matters more than the hour.
- **Short freeze:** the office store stops taking orders during the switch, so no order lands on the wrong side.
- Expected freeze: about **5–15 minutes**. Worst case at peak rate is about **SAR 30–95** in lost sales, much less off-season, and some customers simply come back later.

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "DMS gives zero downtime because the office keeps selling during the switch" | Misunderstanding. That means two databases taking orders at once. AWS says DMS bidirectional replication "isn't intended as a full multi-master solution" and "doesn't include conflict detection or resolution". Order numbers would collide (lost orders) and the last item could be sold twice. DMS is designed for one side taking orders at a time. |
| "DMS is too expensive" | False. One small replication instance for a few hours costs a few dollars, new accounts get free credits, and DMS data transfer is free. Cost is not the reason. |
| "Migrate at the quietest hour" | Weak on its own: customers are spread across time zones (Indonesia, Egypt, Turkey…). The season matters more. |
| "Minimal downtime requires DMS" | No. The downtime is set by the switch, not the copy. The short DNS TTL and a brief freeze deliver it, whatever tool copies the data. |

**Not yet confirmed on an AWS page:** the exact DMS cutover steps ("stop writes, wait for it to catch up, switch"). That's standard practice, but the pages checked don't spell it out.

### Still open (moved to the checklist)

- The exact cutover steps (when to freeze, how to switch, how to verify). See checklist: "Cutover sequence".
- Which of the 7 Rs. The two realistic ones are **Rehost** (lift and shift: same app on plain servers, e.g. app and MySQL on EC2) and **Replatform** (keep the code, swap parts for managed services through configuration only). Decisions #1 and #2 are already Replatform choices. See checklist: "Which of the 7 Rs".

## 4. HTTPS and entry point: CloudFront in front of the load balancer (chosen)

**Decision:** Customers reach the store through **one CloudFront address** (`*.cloudfront.net`). CloudFront serves HTTPS with its own built-in certificate, sends `/images/*` to S3 (decision #2) and forwards everything else to the load balancer, which accepts traffic **only from CloudFront**.

### Facts that shaped it

- Should-have: **the store is served over HTTPS.**
- ACM and Route 53 aren't allowed, so there's **no custom domain**; we use AWS-provided addresses.
- HTTPS needs a certificate that matches the **exact address** customers type.

### What CloudFront does

CloudFront is a network of edge locations in many cities. A customer connects to the **nearest** one, not to our Region.

- **Photos:** the edge keeps a copy. The first request fetches it from S3; later ones are served instantly from the edge.
- **Pages (product list, cart, checkout, admin):** the edge **forwards** the request to the load balancer and passes the answer back. No copy is kept.
- **HTTPS** is handled at the edge, using CloudFront's own certificate for `*.cloudfront.net` (no ACM involved).

### Why CloudFront in front: business reasons

1. **It's the only way to meet the HTTPS requirement under the hackathon's rules.** CloudFront provides the certificate for its own address, with no domain, no certificate to buy and no renewals.
2. **It's already in the design.** We use CloudFront for photos (#2). One setup serves photos from S3 and pages from the load balancer, so customers use one address for everything.
3. **No meaningful extra cost.**
   - CloudFront → customer: normal CloudFront pricing, mostly covered by the free tier at our size.
   - S3 / load balancer → CloudFront (origin fetches): **free**.
   - CloudFront → load balancer carrying customer data (POSTs such as order forms): about **$0.02/GB**. An order is about 1 KB, so a million orders ≈ 1 GB ≈ $0.02.

### Option A: load balancer alone (rejected)

- **As an entry point it's valid:** it spreads traffic, survives a stopped server, and customers can browse and order over plain `http://`. It meets the must-haves.
- **For HTTPS it doesn't work in the hackathon.** The load balancer's address (`*.elb.amazonaws.com`) belongs to Amazon, so we can't get a trusted certificate for it, and we have no domain of our own. A self-signed certificate would show customers a browser security warning.
- **In the real world it could work** if Abu Khalid owns a domain: a certificate from an outside provider (e.g. the free Let's Encrypt), uploaded to IAM and attached to the load balancer (IAM certificates are supported but must be **renewed by hand**, every 90 days for Let's Encrypt).
- Its strengths (one less service, nothing cached by mistake, simplest to debug) don't outweigh missing the HTTPS requirement.

### What B requires (conditions for the decision to hold)

1. **Caching off for pages.** Pages, cart, checkout and admin use the managed "CachingDisabled" policy, and POST is allowed through to the load balancer. Rule: cache what's the same for everyone (photos); never cache what's personal or changes over time (pages). Otherwise, for example, Fatma could be shown Ahmed's cached cart, a sold-out item could still show "In stock", or Khalid's admin order list could be shown to a stranger.
2. **The load balancer accepts only CloudFront.** AWS's recommended method: CloudFront adds a secret header, and the load balancer rejects any request without it (optionally also restricting its security group to CloudFront's managed address list). Otherwise people could bypass CloudFront and use plain HTTP.

### Known limitations (stated honestly)

- **CloudFront → load balancer is plain HTTP.** The load balancer has no certificate, and CloudFront refuses self-signed certificates for its origins. Customer → CloudFront is encrypted; the hop from CloudFront to the load balancer isn't.
- **The address is not branded** (`d111abc.cloudfront.net`). The same is true for Option A in the hackathon.

### Verified against AWS docs

IAM-uploaded certificates on the load balancer (manual renewal); CloudFront's built-in certificate for `*.cloudfront.net`; "HTTP only" origin protocol; no self-signed certificates for origins; secret-header method to restrict the load balancer; "CachingDisabled" policy; POST forwarding; multiple origins by path (`/images/*` → S3, default → load balancer); free origin fetches from AWS origins and the POST charge.

**Not confirmed on an AWS page:** that a trusted certificate can't be issued for `*.elb.amazonaws.com` (the docs imply it by requiring a domain name you control, but don't state it).

### Still open (moved to the checklist)

- Exact cache settings for photos vs pages. See checklist: "How are photos stored and named, and what cache settings apply?"
- Security group rules and the secret header. See checklist: "Security group rules".

## 5. Pricing: start On-Demand, commit after a trial period (provisional)

**Decision (provisional, to be confirmed with Pricing Calculator numbers):** Recommend that Abu Khalid **starts On-Demand for the first 1–3 months**, then, once the setup is proven and sized right, **commits to a 1-year plan for the always-on part**. Ramadan extras stay On-Demand either way.

The cost estimate shows **both options regardless**. The should-have requires comparing two pricing options for the always-on part. This decision is only about which one we recommend.

### Facts that shaped it (checked against AWS pages)

- **Always-on part** = the minimum number of app servers (EC2, run by Beanstalk) + the database (RDS). The load balancer, CloudFront and S3 are charged by use, so these plans don't apply to them. Ramadan extra servers come and go, so they're not always-on.
- **How a Savings Plan works:** you commit to a fixed $/hour for 1 year (or 3). Usage up to it gets the discount; usage above it is charged On-Demand automatically. **It can't be cancelled** (only a return within 7 days for small plans).
- **App servers:** Compute Savings Plan (EC2, Fargate, Lambda; up to 66% off; flexible across instance family, size, AZ and Region).
- **Database: not covered by the Compute Savings Plan.** The options are:
  - **Database Savings Plans:** 1-year, no upfront, up to 35% off, but only for "Generation 7 and newer" instances. Not confirmed that our small instance size qualifies.
  - **RDS Reserved Instances:** 1-year no upfront, up to 30% off; also 1- or 3-year with partial or all upfront. Covers Multi-AZ.
- Our instances are small and cheap, so the discount saves a modest amount in absolute money. Exact figures come from the Pricing Calculator.

### How the commitment amount is set

The commitment is set by **our design, not by traffic**. The always-on part runs at 3 AM with zero visitors and at 9 PM with 500. Traffic only decides the extra servers, which are always On-Demand. Analogy: permanent staff (always-on, can be on a 1-year contract) vs temporary workers hired on busy days (On-Demand).

- **The minimum can't go lower.** "No single point of failure" requires servers in **2 AZs**, so at least **2 app servers** always run, plus the database. A simple store is unlikely to need more as a permanent base. So the base is a safe amount to commit to.
- **Going higher** is unlikely for a store this size, but the calculator should also price a second plan on top, to show the difference.
- *Caveat:* the **count** can't go lower, but the **size** could (e.g. if a smaller server proves enough). The Compute Savings Plan is a $/hour amount and is flexible across instance sizes and families. If the servers became cheaper, part of the commitment would go unused. Assumes the 2-AZ / minimum-servers decision (still open in the checklist).

### On-Demand vs Savings Plan: what really separates them

- **On-Demand's only real advantage is no 1-year commitment.** It matters only if the client wants to stop, or the store closes, before the year ends.
- **Otherwise the Savings Plan always wins** for the always-on base, and the real question becomes **which plan** (Compute Savings Plan for the app servers; Database Savings Plan or RDS Reserved Instance for the database).

### Why still start On-Demand, then commit

1. **Ease the client into AWS.** Abu Khalid is new to the cloud. Starting without a commitment avoids overwhelming him with an upfront commitment and lets him get used to AWS first.
2. **Let him test before committing.** After 1–3 months of seeing the store work, committing is an easy, confident decision rather than a leap of faith.
3. **The cost of the test months is small.** The difference between On-Demand and discounted prices for 1–3 months is a small amount (exact figure from the calculator), while it removes the risk of a year-long commitment he might regret.
4. **Ramadan is a free bonus test.** A store moved in December 2026 that starts On-Demand would go through Ramadan 2027 (starting around 8 February 2027) before committing, confirming the sizes under real peak load.
5. **Ramadan extras are irrelevant to the commitment.** They're always charged On-Demand, so they don't affect when to commit.

### Correction to the risk argument

- **Committing too high is the real risk:** you pay every hour for capacity you don't use, for a year.
- **Committing too low costs only a small missed discount:** usage above the plan is charged at On-Demand rates (no worse than not committing), and a second plan can be added without waiting for the first to end. AWS FAQ: "Can I have multiple Savings Plans active at the same time? Yes." The only loss is the discount on the gap until the top-up. Example: $0.03/hr plan in January; in April a $0.02/hr plan is added, so from April $0.05/hr is covered; only January–April's $0.02/hr gap missed the discount. So the risk is lopsided (too high costs far more than too low), which is another reason to wait for real data rather than guess.
- *Not confirmed on an AWS page:* that each plan runs on its own 1-year term from its own purchase date (general knowledge).

### When the commitment is made

- **App servers:** a Compute Savings Plan sized to the proven always-on minimum.
- **Database:** a Database Savings Plan if the instance qualifies, otherwise an RDS Reserved Instance.
- 1 year by default; longer only if Abu Khalid wants it (Database Savings Plans are 1-year only; Compute Savings Plans and RDS Reserved Instances also offer 3 years).

### Still open

- Exact yearly cost of each option and the cost of a 1–3 month trial, from the Pricing Calculator. Then confirm or revise this recommendation. See checklist: "On-Demand, Savings Plan, or a mix for the always-on part?"
- Whether our database instance size qualifies for Database Savings Plans.

## 6. Number of AZs: subnets in 3 AZs (chosen)

**Decision:** Create subnets in **3 AZs** (assumes the assigned Region has at least 3). How many servers run, and in how many AZs, is decided separately.

### Two separate settings

- **AZs with subnets:** where Auto Scaling and RDS are *allowed* to place resources. Subnets are free.
- **Minimum running servers:** paid every hour. With a minimum of 2, only 2 AZs host a server at once. The third AZ costs nothing until it's used.

### Why 3

- **Free extra placement option.** If one AZ fails and another is short of capacity, Auto Scaling still has somewhere to start replacement servers.
- **Limits on going further:** the Region fixes the maximum AZ count, and every extra AZ adds less benefit than the one before.

### What can make an extra AZ cost money (decided elsewhere)

- **NAT gateways**, if private servers need internet access: one per AZ is standard, charged hourly. See checklist: "How do servers in private subnets reach the internet".
- **A server in every AZ** raises the minimum to 3 (about 50% more app cost). See checklist: "Minimum and maximum number of app servers".

## 7. Database availability: RDS Multi-AZ DB instance, one standby (chosen)

**Decision:** Run RDS MySQL as a **Multi-AZ DB instance**: a primary in one AZ and a synchronous standby in another. RDS fails over to the standby automatically.

### Facts that shaped it

- Must-have: if one server or a whole data centre stops, **the store keeps taking orders**.
- In this store, **everything customers see comes from the database**: product list, product pages and cart totals (`cart_lines()` reads products). If the database is down, the whole store is down, not just checkout.
- The cart lives in the customer's **session cookie**, not the database. It's emptied only after the order commits (`app.py:267`).
- The app opens a **new database connection for every request** (`app.py:61-71`), so after a failover the next request reaches the new primary without restarting anything.
- The checkout is **one transaction** (stock update + order + order items, then commit). If the database fails before commit, everything rolls back.
- Downtime cost: about **SAR 375/hour** on Ramadan's busiest nights.

### The three options

- **A: Single-AZ.** One instance. Cheapest, no added write latency. If it or its AZ fails, someone must restore from a backup into a new instance: manual, slower, and recent orders can be lost.
- **B: Multi-AZ DB instance (one standby).** AWS: "synchronous standby replica in a different Availability Zone". Automatic failover. The standby can't serve reads. Writes can be slightly slower. Two instances to pay for.
- **C: Multi-AZ DB cluster (two readable standbys).** Writer + 2 readers in 3 AZs; a commit waits for at least one reader ("semisynchronous"). Survives losing two AZs.

### Why B: business reasons

1. **No one has to act at 2 AM.** Failover is automatic. With A, a night-time failure in Ramadan waits until Khalid wakes up and knows how to restore, which is how last year's outage cost about SAR 18,000.
2. **No confirmed order is ever lost.** Each commit is in both AZs before the customer sees the confirmation.
3. **Customers lose seconds to minutes, not their order.** During the failover pages show the store's "We'll be right back" page (503). The cart is kept in the cookie, an unfinished checkout is rolled back cleanly (no stock wrongly taken), and the customer clicks "Place order" again once it's back.
4. **Less downtime during AWS maintenance.** AWS: Multi-AZ "can enhance availability during planned system maintenance".

### What customers actually see (accurate claim for Q&A)

"A short pause, then the same customer completes the same order; no confirmed order is lost." **Not** "nothing happens": every page fails during the failover, because all pages read the database.

**Edge case:** if the database commits an order and fails before the customer sees the confirmation, the order exists but the customer sees an error, keeps the cart, and may order twice. Rare; a judge could ask.

### Why not C

| Reason | Detail |
|---|---|
| Its main advantage doesn't apply | Readable standbys only help if the store sends reads to a second address. The store has one `DB_HOST`, so that needs a code change, which isn't allowed. |
| It pays for a rare event | Three instances run and are paid **every hour** (all three AZs are used, unlike empty app subnets) to survive two AZs failing at once, which is close to a whole-Region failure (covered by the DR stretch goal instead). |
| Probably not "small" | No `db.t` classes are supported; the smallest are classes like `db.m5d`. The brief doesn't define "small", so this is our reading, not a fact. |

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "With B a customer mid-checkout doesn't notice anything" | False. The database is unreachable during the failover, so every page, including checkout, fails until it's back. The cart and confirmed orders survive; the pause doesn't disappear. |
| "C's third AZ may not even be used" | Wrong for C. That's true of empty app subnets, but C runs one database instance in each of the three AZs, all paid every hour. |
| "A is fine because backups can restore it" | Restore needs a person and time, and loses orders since the last restore point. It fails "the store keeps taking orders". |

### Verified against AWS docs

Synchronous standby; standby not readable; possible higher write/commit latency; helps during planned maintenance; cluster = writer + two readers in three AZs, semisynchronous, readers serve reads; cluster's supported classes (no `db.t`); all options priced per DB instance-hour.

**Not confirmed on an AWS page:** the failover duration for a Multi-AZ DB instance; how fast the database address switches to the standby; that Multi-AZ costs exactly double for our instance size (a storage example on the pricing page doubles exactly); the Single-AZ restore time and latest restore point.

## 8. App servers: minimum 2 (chosen), maximum 5 (provisional)

**Decision:** Auto Scaling runs **at least 2** app servers (in 2 of our 3 AZs) and **at most 5** (provisional, to confirm with the Pricing Calculator and the load test).

### Facts that shaped it

- Must-have: if **one** server or **one** data centre stops, the store keeps taking orders. It covers one failure at a time, then automatic repair. It doesn't require surviving a second failure during the repair.
- Traffic: about **300 visitors/day** normally, **3,000/day** in the last 10 nights of Ramadan.
- Estimate (assumptions: 10 pages per visit, 20% of the day in the busiest hour): about **0.2 requests/s** normally, **1.7 requests/s** at the Ramadan peak hour. Photos come from CloudFront/S3, so servers only render HTML from simple queries on 30 products. A small server with a few gunicorn workers typically handles tens of requests/s. **So one small server can carry the whole store, even at peak.** *Estimate, not measured: the load-test stretch goal is the proof.*

### Minimum: 2 over 3, business reasons

1. **2 meets the requirement.** One server dies → the other keeps taking orders → Auto Scaling replaces it in a few minutes. It passes the live failure test.
2. **A third server adds no needed capacity.** The smallest size already handles the traffic, so the comparison is 2 small vs 3 small, and the third one would only buy resilience.
3. **The resilience it buys isn't worth it.**
   - *Second failure during the few-minute repair:* rare, and a few minutes at about SAR 375/hour peak is a few riyals.
   - *Two AZs failing at once:* a third server **can't save the store**, because the database (§7) lives in 2 AZs. If those two fail, the store is down however many app servers survive. **The app layer is as resilient as the database it depends on.**
4. **About 50% less always-on app cost** than 3, and a smaller Savings Plan commitment later (§5).

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "3 prevents a single point of failure at all times" | Not what the requirement asks (one failure, then repair). Taken literally, 3 doesn't achieve it either: it just moves the problem to a third failure. |
| "It's 2 big servers vs 3 small" | Wrong comparison. The smallest size suffices, so it's 2 small vs 3 small. |
| "Max = enough servers for 3,000 visitors/day" | That gives 1–2 servers, i.e. max ≤ min, so Auto Scaling could never add capacity, which fails the "Ready for Ramadan" must-have. Also, the maximum is a number of servers, not visitors. |

### Maximum: the rule

- **It only matters when something has gone wrong.** In normal operation and the expected Ramadan peak it's never reached, and a higher maximum costs nothing unless servers actually run.
- **Lower bound (floor):** above the minimum, high enough that adding capacity is visible (must-have, load test), with room for our estimate being wrong, growth, Hajj, and an AZ failing during Ramadan.
- **Upper bound (ceiling): the database, not money.**
  - Each server opens up to about one connection per gunicorn worker, so **max ≤ DB connection limit ÷ connections per server, minus a margin**. Beyond that the store fails with "too many connections" *because* it scaled.
  - If the database is the bottleneck, more app servers don't help anyway.
- **Cost is a weak ceiling with small servers.** In a runaway (bug or bots), the extra servers cost little (example: 3 extra × 48 h × ~$0.01/h ≈ $1.50; *price to confirm for our Region*).
- **The maximum doesn't limit an attack's other costs:** CloudFront requests, load balancer usage and data transfer grow with every request. Only the spending alert (Budgets) covers those, and it warns, it doesn't block.
- If the floor ends up above the ceiling, the database is too small: revisit its size.

### Why 5 (provisional)

- **Floor:** the estimate says the Ramadan peak needs about 1 server. 5 gives about 5× margin for estimate error, growth, Hajj, and an AZ failing during Ramadan.
- **Ceiling:** 5 servers × 2 workers = 10 DB connections vs about 60 allowed. A runaway costs a few dollars a week.
- **Money argues for a higher maximum, not a lower one.** Too low: a real spike hits the cap and peak sales are lost (about SAR 375/h ≈ $100). Too high: extra server-hours at about $0.01 each (*to confirm*). What really limits the maximum is the shared database and the fact that, during a bot flood, extra servers only serve bots.
- **What the later check must answer: is 5 *enough*,** not "is 5 too expensive". Pricing Calculator: worst case, 5 servers for a month, shown to Abu Khalid. Load test: requests one server really handles.

### How 5 gets tuned (what we tell Abu Khalid)

> "The store adds servers by itself when it gets busy, up to a safety limit that also caps the bill. We set that limit with a large margin, test it under simulated Ramadan traffic, and adjust it from what the store actually needs. Changing it is a setting, not a rebuild."

- **Load test** (simulation): how many requests one server really handles, so servers needed at peak = peak load ÷ per-server capacity.
- **Real Ramadan data** (better): CloudWatch shows how many servers actually ran, and how busy they were, on the busiest nights. Because the client starts On-Demand for 1–3 months (§5), a December migration runs through Ramadan 2027 before any commitment. That one data set confirms the server size, min/max and the Savings Plan amount together.
- **Maximum = servers needed at peak + margin**, not the needed number itself.

### Attack exposure (residual risk)

- Network floods: blocked by Shield Standard (automatic, free). Going around CloudFront: blocked by the secret header (§4). Photo floods: served from CloudFront's cache.
- **Page floods through CloudFront are not blocked**: pages aren't cached, so every request reaches a server and the database. Servers scale to the maximum; beyond it, or if the database saturates first, real customers get errors. CloudFront and load balancer costs grow per request; only the spending alert warns.
- The fix would be **AWS WAF** rate limiting on CloudFront, which **isn't on the allowed list**. Present it as an accepted residual risk with a real-world recommendation.

### Still open

- Confirm the maximum: Pricing Calculator worst case and load test.
- The RDS connection limit for our database size. **Verified:** default `max_connections` = `DBInstanceClassMemory/12582880` (about MB/12); AWS: db.t3.micro ≈ **60**. The app opens at most one connection per gunicorn sync worker (opened per request, closed after it), and the README runs 2 workers. So 10 servers × 2 workers = 20 connections, far below 60. **The ceiling is real but far away at our sizes;** it only binds with many workers per server or a very high maximum.
- Whether Beanstalk deploy policies that start extra servers count against the maximum. See the deployment items.
- Whether an AZ failure slows down replacements (many customers relaunching at once). *Plausible, not confirmed.*

## 9. Whole-Region failure (stretch goal #2): B, backup and restore (chosen); C offered as an upgrade

> **Updated by §27.1 and §27.3:** second Region is Frankfurt (main Region UAE); target recovery time is 4 hours.

**Decision:** Keep **copies of the data in a second Region**: RDS automated backups replicated there (snapshots + transaction logs, so point-in-time restore works there) and photos copied by S3 Cross-Region Replication. If our Region fails, **Khalid** rebuilds the store there from a **tested written guide** and points CloudFront at it. The business case shows **C (a running cross-Region read replica)** priced next to B as an option Abu Khalid can choose if he wants more safety.

**Target recovery time:** *still open.* It's made of three parts: **time to notice + waiting time before starting (X) + rebuild time**. It gets an estimate first, then a measured number from the first practice run.

### Framing

- The one-Region rule (*"Work only in the Region your organizers assign"*) limits **the hackathon sandbox**, not Abu Khalid's real account. So the plan is for the real store and is **presented on slides, not built or demoed.** *This is our reading; it's on the list of questions for the organizers.*
- Not using a second Region is still a valid choice (option A), but only as a business decision ("not worth the money"), not because the rules force it.

### Facts that shaped it

- A Region failure takes down the app servers, the load balancer, **both** RDS instances (Multi-AZ covers an AZ, not a Region) and the photo bucket. **CloudFront is global**, so the store's link survives: recovery means putting a working copy behind it, with no DNS change (Route 53 isn't allowed).
- CloudFront can switch to a backup origin automatically **only for GET/HEAD/OPTIONS, not POST** (verified). Orders can't fail over by themselves, so a person has to switch.
- AWS's DR whitepaper gives **no numeric recovery times** for the strategies (verified). Every time below is our own estimate.
- Downtime costs about SAR 375/h on peak Ramadan nights, and about a tenth of that on normal days. A whole-Region failure is much rarer than the AZ failure already handled.

### The options

| Option | Kept ready in 2nd Region | Recovery *(estimate)* | Orders lost | Extra cost/month *(rough, confirm in calculator)* |
|---|---|---|---|---|
| A. Nothing | Nothing | AWS decides (hours to days) | Probably none, not guaranteed | $0 |
| **B. Data copies** | Replicated backups + photo copy | ~1–3 h rebuild | Minutes | **$0.52 (≈ SAR 23/year, calculator §26)** |
| C. Running DB copy | Cross-Region read replica + photo copy | ~30–60 min | Seconds | **$14.03 (≈ SAR 631/year, calculator §26)** |
| D. DB copy + small app | C + 1 server + load balancer | ~10–20 min | Seconds | ~$40 |
| E. Office PC | Exports + photos outside AWS, PC kept | ~1–2 h | Since last export | PC kept: ≥ SAR 1,500/year |
| Active/active | Both Regions take orders | Near zero | — | Ruled out: needs writes to two databases, and the store has one `DB_HOST` (code change) |

### Why B: business reasons

1. **Data survives the worst case for almost nothing.** In a Region failure the data usually comes back with the Region. B covers the rare case where it doesn't, and with it the backups, which also live in that Region. About $1–3/month.
2. **C costs more than it saves.** B vs C means up to about 2 more hours of downtime plus a few minutes of orders, in an event that may never happen. Even at the worst moment that's about SAR 750 once, against SAR 675 **every year** for C. Shown to Abu Khalid as an upgrade he can choose if he wants more safety.
3. **The office PC can't be the fallback.** Keeping it costs at least SAR 1,500/year (replaced every 3 years), more than C, for a worse result. It brings back the weaknesses of today's setup, and it's the "second PC" quick fix the brief asks us to explain doesn't work.

### Who recovers, and how

- **Khalid** (24, CS student, maintains the store part-time). He's the only technical person and already knows the setup. An outside contractor would need account access, may not be reachable at 2 AM in Ramadan, and costs money to keep on call.
- **From a tested written guide** (console steps). It must include **a rule for when to start**: "if the store has been down for X and AWS reports a Region problem, start the recovery." Most Region problems are partial and short, so starting too early wastes hours.
- **A practice run once a year, before Ramadan.** It proves the guide still matches the setup, gives Khalid real experience, and **measures the real recovery time** for our target. Cost: a few hours of his time (SAR 50/h) plus a few dollars of AWS usage, deleted afterwards.
- His need, "a setup he can run without staying up at night", still holds for everyday failures (server, AZ), which repair themselves. Only a very rare event needs him.
- **Not chosen, for now:** a script (faster, but someone has to write and maintain it); a CloudFormation template (most reliable, but banned in the sandbox, so it could only be proposed).

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "A loses data, so it's out" | Overstated: data usually comes back with the Region. B insures the rare case where it doesn't, which is a cheap-insurance argument, not a fix for a likely loss. |
| "B plus falling back to the office PC" | B's copies are RDS backups in AWS and can't be loaded onto the PC. That needs separate exports (option E). And keeping the PC costs more than C. |
| "C only gains a few minutes" | It gains up to about 2 hours of recovery time plus a few minutes of orders. B still wins, but with the right numbers. |
| "Target = whatever B takes" | Circular. The target must be acceptable to the business **and** achievable by B. |
| "An AI assistant (Bedrock) instead of a written guide, for GenAI points" | The GenAI bonus is defined as writing product descriptions in customers' languages, so this probably doesn't score. The prompt still needs the written guide inside it. It can give a wrong step at the worst moment. And Bedrock in our Region goes down with it. Cost was not the problem. |

### Verified against AWS docs

Cross-Region read replicas for MySQL (with higher lag, and cross-Region data transfer charged); replicated automated backups for MySQL with point-in-time restore in the destination Region; S3 Cross-Region Replication (needs versioning on both buckets); CloudFront origin failover only for GET/HEAD/OPTIONS; the whitepaper's four strategies with no numeric recovery times; CloudFront metrics sent to US East (N. Virginia).

### Still open

- **Target recovery time:** notice + X + rebuild, with numbers.
- **Will the "store down" alert arrive if our Region fails?** An alarm inside our Region probably won't (*inferred: alarms and SNS topics look per-Region, not stated outright*). An alarm on CloudFront's 5xx error rate in N. Virginia, or a CloudWatch Synthetics canary in another Region, would. Decided at the alerts item.
- ~~Price C, B's storage and transfer in the Pricing Calculator~~ done: B $0.52/month, C $14.03/month (§26). Practice run still unpriced (a few dollars once a year).
- Organizers: is the DR plan for the client's real setup (other Regions allowed)?

---

## 10. Which of the 7 Rs: Replatform (chosen) over Rehost *(written by agy)*

**Decision:** Follow the **Replatform** ("lift, tinker, and shift") migration strategy.

**Ruled out before this discussion:** Retire, Retain, Repurchase, and Relocate (do not fit migrating a custom Python shop from an office PC to AWS); **Refactor** (ruled out by the hackathon rule: *"You may change the store's configuration and deployment, but not rewrite the store itself"*).

### Why Replatform over Rehost: business reasons

1. **Zero code changes to the store.** `app.py` stays completely untouched; we only supply the environment variables the app already supports (`DB_HOST`, `IMAGE_BASE_URL`, `SECRET_KEY`, `DB_SSL_CA`, etc.).
2. **Matches the architecture choices already made.** Moving hosting to Elastic Beanstalk (§1), photos to S3 + CloudFront (§2), and MySQL to Multi-AZ RDS (§7) are classic Replatform swaps — changing the infrastructure platform around unchanged application code.
3. **Less ongoing maintenance for Khalid.** Rather than managing raw EC2 OS patching, manual MySQL backups, and failover scripts (which Rehost leaves on his shoulders), Khalid spends a few hours once learning the AWS console workflows for managed services instead of dealing with recurring operational problems later.

### Arguments we considered and tested

| Argument / challenge | Answer |
|---|---|
| "You changed hosting, DB, photos, secrets, and maybe Bedrock — isn't that **Refactor**?" | No. Zero lines of `app.py` or the database schema are rewritten; only the surrounding managed layers are swapped via existing environment configuration. (Even the optional GenAI bonus populates `product_descriptions` from outside without changing the store's code.) |
| "Khalid already knows Flask + MySQL on one machine — wouldn't **Rehost** on EC2 be simpler?" | Rehost keeps OS patching, DB backups, and failover risks with Khalid. As a CS student, spending a few hours once to learn Beanstalk/RDS/S3 console workflows is much cheaper than hours of firefighting incidents under Rehost. |

---

## 11. Server access without SSH: Logs-first + Session Manager break-glass (chosen) *(written by agy)*

**Decision (Option C):** Run a **logs-first workflow** day-to-day (inspect Elastic Beanstalk / CloudWatch logs; never hand-edit running servers; let Auto Scaling terminate and replace unhealthy instances), while keeping **AWS Systems Manager Session Manager** enabled (`AmazonSSMManagedInstanceCore` on the EC2 instance role) as an IAM-gated escape hatch for Phase 2 build-day troubleshooting and one-off VPC tasks (such as checking private RDS connectivity or running a DB load). **Port 22 (SSH) stays closed everywhere, with no `.pem` keys.**

### The options compared

- **Option A: Session Manager as routine server access.** Convenient, but treating it like everyday SSH encourages manual one-off fixes on an instance that disappear when Auto Scaling replaces or scales servers (configuration drift).
- **Option B: No shell access at all (logs + replace only).** Smallest possible access surface and zero SSM network dependency, but slows down 6-hour Phase 2 build-day debugging (waiting on log bundles to check env vars, Gunicorn, or DB connectivity) and closes off an easy VPC shell path into private RDS.
- **Option C (chosen): Logs-first + Session Manager for break-glass / build day.** Combines immutable-server discipline in normal ops with fast, keyless, IAM-logged shell access when genuinely needed.
- **SSH / Bastion host (ruled out):** Violates Must-have #6 (*"No server is open to remote login from anywhere"*) and requires managing SSH keys.

### Why Option C: business reasons

1. **Meets security with zero key management.** No inbound port 22, no `.pem` files for Khalid to store, lose, or rotate.
2. **Prevents servers drifting apart.** Because nothing is patched interactively on individual EC2 boxes, every instance launched during a Ramadan spike behaves identically.
3. **Keeps Phase 2 build day fast.** If something fails to boot or reach private RDS during the ~6-hour build, Session Manager lets the team inspect inside the VPC in seconds.

### Still open / Revisit note

- **Revisit once the Network / private-subnet NAT decision is made:** Session Manager's agent requires **outbound HTTPS (port 443)** from EC2 instances to the AWS Systems Manager API (the same outbound AWS-API direction Parameter Store and Beanstalk also rely on; completely separate from CloudFront's inbound customer HTTPS in §4). If servers are placed in private subnets **without a NAT Gateway**, confirm how SSM/Parameter Store reach AWS endpoints (e.g., paid VPC Interface Endpoints vs another subnet/NAT option).

---

## 12. Optional GenAI bonus: AI log-summarizer idea (open discussion note) *(written by agy)*

> **Superseded by §30 (2026-12-04):** the GenAI feature is the weekly AI sales adviser. Product descriptions and this log-summarizer stay as later ideas.

**Idea raised:** Add an on-demand **Lambda + Amazon Bedrock** function that reads and summarizes CloudWatch/Beanstalk logs when requested so Khalid gets a quick overview when debugging instead of spending time reading raw logs (only incurs cost when invoked, could reduce troubleshooting time).

### Facts checked against the brief and starter repo

- **Phase 1 Slide 5** asks for *"an idea for using Amazon Bedrock to help the shop, such as product descriptions in customers' own languages. Say which model you would use, why, and what the customer experiences. This is not required to score full marks."* (A log summarizer helps Khalid internally rather than changing what the customer experiences.)
- **Phase 2 Stretch Goal #5** is specific (no *"such as"*): *"a separate small tool, for example a Lambda function, that uses Amazon Bedrock to write product descriptions in customers' languages and saves them to the database, without changing the store's code."*
- **Starter repo (`store.sql` + `app.py`):** Already includes the empty `product_descriptions` table and the `/lang/<code>` language switcher that activates automatically once rows exist.
- **Operational caveats:** Multi-AZ RDS + Auto Scaling already handle routine server/AZ crashes automatically without Khalid reading logs; for a 294-line Flask app (`app.py`), CloudWatch alarms/logs are short; and in a full-Region outage, Bedrock in that Region may also be impacted.

### Still open (to continue with Claude)

- Decide whether to keep **Bedrock product-description generation** as the primary GenAI feature for Stretch Goal #5 points and list the **AI log summarizer** only as an optional "Phase 2+ / Slide 10 future improvement" (or confirm with organizers whether alternative Bedrock ops tools earn the bonus).

## 10. Instance sizes: app t4g.micro, database db.t4g.micro (chosen; t3 as fallback)

**Decision:** App servers are **t4g.micro** (Graviton/ARM). The database is **db.t4g.micro** (Multi-AZ, so 2 instances). If t4g doesn't work on the platform, the fallback is **t3.micro / db.t3.micro**, which has the same size. Only the instance type changes, with no redesign.

### Facts that shaped it

- Rule: "Only small instance sizes are allowed" ("small" undefined; organizer question).
- Load (§8 estimate): ~0.2 requests/s normally, **~1.7 requests/s at the Ramadan peak** for the whole store. Photos come from CloudFront.
- Data: a small shop's catalogue. The 30 products are sample data, not a limit, but even 1,000 products and tens of thousands of orders take only a few MB. Photos are in S3, not the database.
- Every always-on instance is paid every hour: at least 2 app + 2 DB (§7, §8). The later Savings Plan commits to this size.

### Measured (local run, 2026-12-01)

The real store code, gunicorn with 2 workers (as in the README), on a laptop Intel i5 with SQLite standing in for MySQL. 3,000 requests spread over the home page, product pages, a category and the cart.

| Measured | Result |
|---|---|
| Memory of the whole app (gunicorn master + 2 workers), under load | **~104 MB** (~38 MB per worker) |
| CPU per request | **~2 ms** |

### Why micro is enough

- **App memory:** 104 MB of 1 GB leaves ~900 MB for the OS, nginx and Beanstalk's helper programs. Doubling the workers adds ~76 MB. *Not measured: what the OS and Beanstalk's helpers use. Check on a real server (`free -m`).*
- **App CPU:** t4g.micro = 2 vCPU at a **10% baseline each** (verified) = 200 ms of CPU per second, indefinitely at no extra cost. **Assumption:** Graviton + real MySQL over the network is 3× slower than the laptop, so ~6 ms/request. Sustained capacity ≈ **33 requests/s per server**, plus short bursts up to 2 full vCPUs. The peak is ~0.85 requests/s per server, **about 40× below baseline**.
- **Database:** the data fits in memory many times over. Connections: 5 servers × 2 workers = **10 of ~60** (verified, §8). The queries are simple reads on small tables. *Not measured on real MySQL.*
- **Burstable charges:** EC2 and RDS T-instances run in **Unlimited mode by default** (verified). CPU above baseline averaged over a day is charged: **$0.04/vCPU-hour (EC2 T4g), $0.075 (RDS)**. At 40× below baseline this only happens if something is wrong (a bot flood or a bug), which the spending alert covers.

### Why micro over small

Small doubles the always-on cost (×2 again for the Multi-AZ DB) for memory and CPU the measurements say aren't needed. If the load test or real Ramadan data show otherwise, the size is a setting change.

### Why t4g over t3

- **Same size, lower price** on every always-on instance, every hour. *Exact gap to confirm in the Pricing Calculator.*
- **The risk is outside our code** (we can't rewrite the store), in two places:
  - **Platform:** RDS **db.t4g.micro supports MySQL 8.0 and 8.4.** Beanstalk **supports arm64 (Graviton) instances**, but its Graviton note names Amazon Linux 2 only. *Python on Amazon Linux 2023 + arm64 isn't explicitly confirmed.*
  - **Dependencies:** Flask, PyMySQL and gunicorn are pure Python. `cryptography` has compiled parts and needs an ARM build. *Likely available, unconfirmed.*
- **What makes the risk acceptable is the fallback:** t3.micro is the same size (2 vCPU, 1 GB, 10% baseline, verified). Phase 2 plan: deploy on t4g first; if it fails, switch to t3 within minutes.

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Size for 30 products" | 30 is sample data. The real argument is that data stays a few MB for any small shop and photos aren't in the database. Server size depends on requests per second, not product count. |
| "No compatibility concern if we program it correctly" | We don't write or change the code. The risk is in the platform and compiled dependencies. The fallback to t3 is what makes it safe. |

### Still open (updated with Phase 2 live measurements, 2026-12-08)

- **Measured real server memory (`free -m`, sandbox `t3.micro`, AL2023 Python 3.12, 5 Gunicorn workers):** **`394 MiB` used / `916 MiB` total** (`373 MiB` available, `0` swap). Confirms `1 GiB` micro fits OS + Beanstalk + 5 workers + `notifier.py` + `adviser.py`, and empirically rules out `512 MiB` `t4g.nano` (~450 MiB usable) unless worker count is reduced (§27.6).
- **Load test completed (`deploy/load_test.py`):** Verified Auto Scaling triggers cleanly (`2 → 3 → 2` instances above 40% CPU for 5 min) on `t3.micro`.
- **Sandbox constraint vs. production:** The hackathon sandbox (`us-east-1`) restricts EC2/RDS to `t3.micro` / `db.t3.micro` (our documented fallback). Production UAE (`me-central-1`) remains `t4g.micro` / `db.t4g.micro`; confirming Beanstalk Python on AL2023 `arm64` + `cryptography` wheel installation stays as a pre-cutover check in the UAE account.
- ~~t4g vs t3 prices for our Region in the Pricing Calculator~~ done in §26 and §27.8.

## 13. How the app runs: gunicorn via a Procfile, 5 workers, 1 thread each (chosen)

**Decision:** The store runs under **gunicorn**, started by a **Procfile** in the deploy bundle:
`web: gunicorn --bind :8000 --workers 5 app:app` (one thread per worker, gunicorn's default sync worker). Beanstalk's nginx stays in front (default).

### Facts that shaped it

- The README runs `gunicorn -w 2 -b 0.0.0.0:8000 app:app` and calls it the production server. gunicorn is already in `requirements.txt`.
- Beanstalk's Python platform uses gunicorn by default, with nginx in front by default (AWS docs, verified). The docs **don't state the default worker count**, and the store's entry point is `app.py` / `app`, not `application.py`.
- A Procfile overrides Beanstalk's `aws:elasticbeanstalk:container:python` settings (AWS docs, verified).
- The store opens **one DB connection per request** and closes it at the end of the request (`get_db` / `teardown_appcontext` in `app.py`).
- Measured (§10 sizing): ~38 MB per worker, ~2 ms CPU per request. t4g.micro = 2 vCPU at 10% baseline, 1 GB.

### Why a Procfile over Beanstalk settings (A)

1. **Same command as the README.** Khalid can run the exact production command locally to test a change before deploying.
2. **No hidden defaults.** Every setting is written down. Nothing changes silently when AWS updates the platform.
3. **Every gunicorn option is available** (timeout, logging, …), not just processes and threads.

Cost: one small file in the bundle. This is configuration, so it's allowed. *(Final wording for the judges still to come: one sentence that covers all three.)*

### Why 5 workers (B)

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

### Why 1 thread per worker

5 workers already cover far more concurrency than the load needs (peak ≈ 0.85 requests/s per server, ~20 ms each). Threads would add complexity for no gain. It also keeps the connection maths simple: one worker = at most one DB connection.

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Follow the official gunicorn docs because they're the true documentation" | Neither source is written for our servers. What decides it is whose assumptions match, plus checking 5 against our memory and connection limits. |
| "Flask development server" | Single process. The README itself labels gunicorn as the production server. |

### Downside accepted

During a bot flood, each server can send 5 queries to the database at once instead of 2, so the shared DB is loaded harder. Covered by the max servers (§8) and the spending alert; WAF isn't allowed (§8).

### Knock-on changes

- §8 and §10 (sizing) used 2 workers per server. With 5: connections = 25 of ~60 at max 5 servers (still fits); memory ≈ 190 MB (still fits).
- **Verified in Phase 2 (2026-12-08, sandbox `t3.micro`, AL2023 Python 3.12):** `free -m` measured **`394 MiB` used / `916 MiB` total** (`373 MiB` available, `0` swap) with OS + Beanstalk + 5 Gunicorn workers running, and `deploy/load_test.py` verified automatic `2 → 3 → 2` scaling.

## 14. Scaling trigger: average CPU, scale up fast, scale down slow (chosen; ⚠ flagged for revision)

> **Updated by §27.5:** thresholds are now 40% up / 20% down; the cost argument below was corrected there.

> **⚠ REVISIT:** The metric (CPU) is agreed. The details (bursting and burst charges, why the thresholds are 10% / 4%, flapping, monitoring period) aren't fully understood yet. Go through them again before the slides, and update the thresholds after the load test.

**Decision:** Beanstalk scales on **average CPUUtilization** per server.

| Setting | Value (provisional) |
|---|---|
| Scale up | average CPU > ~10% for 5 min → +1 server |
| Scale down | average CPU < ~4% for 5 min → −1 server |
| Cooldown | 360 s (Beanstalk default) |
| Min / max | 2 / 5 (§8) |

### Facts that shaped it (verified in the Beanstalk docs)

- Beanstalk uses threshold rules (alarm above / below a value for a duration). The docs don't mention target tracking.
- Default rule: average NetworkOut per server, +1 above 6 MB / −1 below 2 MB over 5 min. Default cooldown 360 s.
- Allowed metrics include CPUUtilization, NetworkIn/Out, RequestCount, Latency, TargetResponseTime, and healthy/unhealthy host counts.
- t4g.micro: 10% CPU baseline per vCPU. Above it, in Unlimited mode (default), extra CPU averaged over a day is charged at ~$0.04/vCPU-hour (§10 sizing).

### Why CPU: business reasons

1. **It measures the resource that actually runs out** on a small server, whatever the cause (more customers, an expensive page, a bug).
2. **The threshold needs no load test:** the 10% baseline. Above it we pay for burst CPU (~$0.04/vCPU-h), which is more than a whole extra small server (~$0.01/h, *Region price to confirm*). So sustained work above baseline means adding a server is the cheaper option.

### Why up fast, down slow

- **The two mistakes don't cost the same.** Scaling up too late loses sales (~SAR 375/h at peak). Scaling down too late costs an extra server (~$0.01/h).
- **5 min** is the shortest useful period with free basic monitoring (metrics every 5 min). 1-minute metrics cost extra per server.
- **Scale-down threshold (4%) well below half of 10%,** so removing a server doesn't push the others straight back over the upper threshold (flapping).
- Reaction ≈ 5 min to detect + a few minutes for a server to start ≈ 10 min. That's fine because Ramadan traffic rises over an evening. Predictable peaks are handled by the next item (scheduled capacity).
- At our estimated peak (~40× below baseline) the rule should almost never fire. It covers bugs, bot floods, and traffic far beyond the estimate.

### Arguments we considered and rejected

| Option | Why not |
|---|---|
| Request count ("peaks show up as requests") | Its threshold needs per-server capacity, which only the load test gives. It's blind to expensive requests or bugs at normal traffic. The load balancer's RequestCount is probably a store-wide total (*aggregation not stated in the docs*), so adding servers wouldn't lower it and scaling could climb to the max. |
| NetworkOut (default) | Photos come from CloudFront/S3, so servers send only small HTML pages. Bytes sent don't track how busy a server is. |
| Latency / response time | It rises for reasons more servers can't fix (a slow database), so it could add servers that don't help. |

### Still open

- Load test: does 10% match the point where a server starts to slow down? Adjust the thresholds.
- Confirm prices (burst vs an extra server) for our Region.
- Whether a deploy's extra servers count toward the maximum (also open in §8).

## 15. Ramadan capacity: react to load only, no scheduled capacity (chosen)

**Decision:** No scheduled scaling action for Ramadan. The CPU rule (§14) adds and removes servers on its own, between min 2 and max 5 (§8).

### Facts that shaped it

- Must-have #3: *"During a peak (10x normal visitors), capacity is added automatically, and removed again afterwards so the shop stops paying for it."* React-only meets it.
- Beanstalk supports scheduled actions (min/max/desired at set times, one-off or cron in UTC; verified). Ramadan moves ~11 days earlier each year.
- Estimated peak ≈ 1.7 requests/s for the whole store, ~1 server's worth. We always run 2 (§8). The CPU rule reacts in ~10 min (§14).
- Customers: local pilgrims plus repeat buyers in Indonesia, Egypt and Turkey, spread across ~5 h of time zones.

### Why react-only: business reasons

1. **A scheduled server would add nothing.** The 2 always-on servers already exceed the estimated peak.
2. **No yearly chore with a silent failure.** A schedule would need re-dating every year. If Khalid forgets, it fires on the wrong dates or not at all, with no warning.
3. **The 10-minute lag is harmless.** Ramadan traffic rises over an evening, not in a single moment like a flash sale, and customers in several countries spread it further.

### If the estimate is wrong

At 10× the estimate (~17 requests/s), the 2 servers still cope (~33 requests/s each at baseline, §10). Beyond that, the CPU rule adds servers in ~10 min, up to the max of 5. *The max is only the ceiling: it's the CPU rule that adds the capacity.*

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Scheduling wastes resources" | Wrong size: one extra server for the last 10 nights ≈ $2–3, versus ~SAR 375/h of peak sales. The real objection is that it adds nothing and needs yearly upkeep. |
| "It's not in the requirements" | That makes skipping it allowed, not better. It's not a reason to give the client. |
| "It holds because the max is 5" | The max is a ceiling, not what adds servers. What holds is the 2-server floor plus the CPU rule's reaction. |
| Scheduled extra capacity (for) | Removes the ~10-min lag at the most valuable time of year. Not needed given the gradual ramp and the floor of 2. Revisit if real Ramadan data shows sudden spikes. |

### Still open

- Check against real Ramadan 2027 data (CloudWatch): did traffic ramp gradually, and did the CPU rule react in time?

## 16. Subnet layout: load balancer and app servers in public subnets, database in private subnets (chosen)

**Decision:** In each of the 3 AZs (§6):
- a **public subnet** for the load balancer and the app servers. The servers get public IPs, and their security group accepts traffic only from the load balancer.
- a **private subnet** for RDS (primary + standby). No route to or from the internet.

This also settles *"how do private servers reach the internet"*: the app servers aren't private, so they reach AWS services (Parameter Store, CloudWatch, Beanstalk, Session Manager) and PyPI through the internet gateway, at no extra cost. The database needs no way out because RDS is managed. Resolves the §11 revisit note.

### Facts that shaped it

- Must-have #6: *"The database cannot be reached from the internet and only the store can talk to it. No server is open to remote login from anywhere."* A private DB subnet plus security groups meets it. App servers in public subnets with locked security groups and no SSH keys (§11) meet it too.
- Inside a VPC, every subnet can reach every other subnet (built-in local route). Security groups, not subnets, decide who may connect.
- Private app servers would still need a way out (deploys, logs, health reports, Parameter Store, Session Manager). Rough options (us-east-1, *to confirm*):
  - NAT gateway: ~$33/month each, ~$66–99 for one per AZ
  - one shared NAT: ~$33/month, but loses outbound if its AZ fails
  - NAT instance: a few $/month, but needs patching and is a single point of failure
  - VPC endpoints: ~$7/month per service per AZ, and no internet, so `pip install` fails unless packages are bundled
- Public app servers: a public IPv4 each, ~$3.6/month (*to confirm*).
- Rough always-on cost of everything else: ~$55/month (*to confirm in the calculator*).

### Why public app servers: business reasons

1. **Every way out for private servers either doubles the bill (NAT gateways) or adds upkeep and a new point of failure (NAT instance, endpoints),** for a small shop's store.
2. **The gain is narrow.** Private only helps on the day a security group rule is changed by mistake. On every other day both layouts block the same traffic. And private + NAT doesn't restrict outbound traffic either.
3. **That mistake is unlikely here.** Beanstalk creates and manages the servers' security groups. No SSH keys exist (§11).
4. **The servers hold no data.** DB is private, photos are in S3, and secrets are in Parameter Store. Servers are replaced automatically.

### Residual risk (state it openly)

- **One wrong security group rule exposes the servers directly.** Impact of a direct hit: the store is reached without CloudFront/HTTPS. SSH still needs a key that doesn't exist.
- **If a server were broken into** through a software flaw, it could read the DB password from Parameter Store and reach the database, which holds customer names, addresses and orders. The DB's own security group (app servers only) and its private subnet still block everyone else.
- Real-world upgrade if the shop grows: private app servers + NAT gateway(s), plus WAF (not allowed here, §8).

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Private, of course" | Not a reason. Option 1 also meets must-have #6, and private has a monthly cost. |
| "DB shares the app's private subnet so the app can reach it" | Subnets don't control access: every subnet in a VPC can reach every other one. Security groups do. |
| "If the security group is right, public is as safe" (alone) | Layered security exists *because* rules get changed by mistake. The full argument is cost vs a narrow gain, plus Beanstalk managing the groups. |
| "Private doubles the cost" (alone) | Only true for NAT gateways. The cheap ways out (NAT instance, endpoints) cost upkeep and reliability instead of money. |

### Still open

- Confirm NAT, IPv4 and endpoint prices for our Region.
- Judges may expect private app servers: be ready to give this trade-off in Q&A.
- Build detail: default VPC has no private subnets, so either create our own VPC or add private subnets to it.

## 17. Security group rules (chosen)

**Decision:**

| Resource | Inbound | Outbound |
|---|---|---|
| Load balancer | port 80, **only from CloudFront's AWS-managed address list** (`com.amazonaws.global.cloudfront.origin-facing`), **plus** the secret-header check (§4) | default (all) |
| App servers | port 80 (nginx), **only from the load balancer's security group**. No port 22. | default (all) |
| Database | port 3306, **only from the app servers' security group** | default (all) |

**Human access to the database** (one-off load in §3, rare checks): **through Session Manager on an app server** (§11), running `load_data.py` / `mysql` from there. No extra rule, and the DB is never made public.

Rules reference *security groups*, not IP addresses, so they keep working as Auto Scaling adds and replaces servers.

### 1. Load balancer: address list + header (1b) over header only (1a)

- **What the list adds:** traffic not from CloudFront (scans, floods aimed at the load balancer's address) is dropped by the security group **before** reaching the load balancer, so it isn't billed as load balancer usage (§8). With the header alone, the load balancer still receives and rejects each such request.
- **Why the header is still needed:** the list covers *all* CloudFront distributions, including other people's. Anyone could point their own distribution at our load balancer. The list stops direct traffic, and the header stops other CloudFront distributions.
- Rejected reason: *"for HTTPS"*. The header already ensures only CloudFront traffic is served. The list is about where other traffic is stopped.
- **Verified in Phase 2 (2026-12-08):** `com.amazonaws.global.cloudfront.origin-facing` uses a **quota weight of 55** out of the default **60** inbound rule slots per security group, so one port-80 rule fits cleanly. Both the prefix-list security group (`dar-al-oud-alb-sg`) and the `X-Origin-Verify` secret header rule (`403` default response) were deployed and verified blocking direct ALB access.

### 2. Outbound: default, all allowed (2a)

- **Restricting would block little:** servers must reach HTTPS 443 anywhere (AWS service addresses and PyPI are public and change), and a broken-into server could send data out over 443 too.
- **Restricting risks breaking deploys** whenever a new address or service is needed.
- Security groups automatically allow replies to accepted requests, so outbound rules never affect serving customers.
- Rejected reason alone: *"don't overcomplicate"*. The real reason is the near-zero gain.

### 3. Human DB access: Session Manager (3a) over a temporary public rule (3b)

1. **3b needs a public database for that window:** RDS must sit in public subnets to be publicly accessible. That contradicts §16 and breaks must-have #6 while open, and "temporary" relies on someone remembering to close it.
2. **3a needs nothing new:** Session Manager is already on (§11). `load_data.py` uses PyMySQL, already installed with the app, and reads the same settings the app has on the server.
3. **It's rare:** the load happens once at cutover. After that, Khalid uses the store's admin page.

**Caveat:** the load runs on a server that also serves customers. If Auto Scaling replaces it mid-load, the session ends. So run it once, in the cutover window, and verify the counts afterwards (30 products, 60 orders).

## 18. App installation: plain source bundle, every package pinned (chosen)

**Decision:** Deploy a **plain source bundle** (store files + Procfile §13 + Beanstalk config). Beanstalk installs packages from PyPI on each new server. `requirements.txt` pins **every** package, including indirect ones (Werkzeug, Jinja2, cffi, …), generated once with `pip freeze` and regenerated only when a package is deliberately upgraded.

### Facts that shaped it

- `requirements.txt` pins 4 packages (Flask, PyMySQL, cryptography, gunicorn), but not the packages they pull in.
- Every new server installs packages at launch: at deploys, scale-ups (§14) and replacements. Since §16, servers reach PyPI.
- `cryptography` contains compiled code, so its files differ by processor (ARM for t4g, x86 for the t3 fallback, §10).

### Why plain bundle + full pinning: business reasons

1. **No manual step on each deploy for Khalid.** Nothing to forget, and no processor-specific flags to get wrong.
2. **Same package versions on every server,** thanks to full pinning, without option 2's build step.
3. **The remaining risk is small:** PyPI must be down at the exact moment a server launches. Both are rare, and a failed launch is retried.

### Options rejected

| Option | Why not |
|---|---|
| 1 without full pinning | Servers launched at different times can get different versions of indirect packages. Usually harmless, occasionally breaking. |
| 2. Packages inside the zip | Removes the PyPI dependency, but adds a manual step on every deploy that must download Linux-ARM files (not the build PC's own). A forgotten or wrong step makes new servers fail to start exactly when scaling or replacement happens. Needs extra lines in `requirements.txt` and changes again for the t3 fallback. |
| 3. Custom server image (AMI) | Brings back OS patching (undoes the reason for Replatform, §10 7 Rs): the image is frozen and must be rebuilt for every security update and package change. One image per processor type (breaks the one-setting t3 fallback, §10 sizing). Must be copied to the DR Region (§9). Saves only ~tens of seconds per launch (*not measured*). |

### Phase 2 status (2026-12-08)

- **Verified:** Exact **19-package** AL2023 Python 3.12 `pip freeze` lockfile captured on the live Beanstalk server and saved in `deploy/requirements.txt` (used across `v2` and `v3.1` rolling deploys). Testing installation on `t4g.micro` (`arm64`) remains for production UAE rollout because the sandbox allows `t3.micro` (`x86_64`) only.

## 19. Secrets: Parameter Store (SecureString), referenced by Beanstalk (chosen)

**Decision:** `SECRET_KEY`, `DB_PASSWORD` and `ADMIN_PASSWORD` (protects `/admin/orders`, `app.py:50`; added 2026-12-02, same reasoning) are stored as **SecureString parameters in Parameter Store**. Beanstalk's environment secrets reference them by address, and each server receives them as environment variables when it starts. Non-secret settings (`DB_HOST`, `DB_USER`, `DB_NAME`, `IMAGE_BASE_URL`, `DB_SSL_CA`) stay as plain Beanstalk environment properties. The servers' IAM role may read **only these three parameters** (§28 adds a fourth, the order notifier's database password, and lets the role publish to the order-email topic).

### Facts that shaped it (verified in the Beanstalk docs unless marked)

- The store reads every setting from environment variables, and we can't change the code. `SECRET_KEY` must be identical on all servers, or carts are lost when a customer is sent to another server.
- Must-have #6: no passwords in code. Secrets Manager isn't allowed; Parameter Store is.
- Beanstalk can fill an environment variable from a Parameter Store parameter **at server start** (platform versions since March 2025). Values aren't refreshed afterwards: a change needs an app restart, and until then servers can hold different values.
- The instance role needs `ssm:GetParameter` (plus `kms:Decrypt` only with a customer-managed key; we use AWS's default key).
- The console doesn't check that the parameter exists or that the permission is granted.
- *Believed, not re-checked:* standard parameters and the default encryption key are free. *Unconfirmed:* plain Beanstalk properties appear readable on the console's settings page.

### Why Parameter Store: business reason

**Khalid isn't trained in security, so we remove the ways a secret leaks by accident:**
- it isn't on the Beanstalk settings page he uses often (screenshots, screen shares, demos)
- it isn't in saved configurations, deploy zips or git, so it can't be copied along with them
- reading it is a separate, deliberate action, under its own IAM permission

Option 2 doesn't stop Khalid himself from reading it: he's the admin. It removes the accidental routes. It also lets a future helper or contractor manage the store without being able to read the secrets.

### Costs accepted

- One-time setup on build day: two parameters + the IAM permission.
- **Silent failure if misconfigured:** a server starts without the values. An empty DB password means every page errors; a missing `SECRET_KEY` only produces a log warning (random key, carts lost between servers). *Check after the first deploy: pages load, and no "SECRET_KEY is not set" warning in the logs.*
- Parameters belong to one Region: add "recreate the 2 parameters" to the DR guide (§9).

### Rejected

| Option / argument | Why not |
|---|---|
| Plain Beanstalk environment properties | Simplest, and meets must-have #6 on paper. But the password sits readable in the configuration Khalid works in, and travels with saved configs or config files in the zip/git. |
| "Option 2 is more secure" (alone) | Against whom? With one admin, nobody is kept out. The real gain is removing accidental leak paths. |

### Same in both options

Changing a secret = update the value, then restart the app servers. Changing the DB password must be coordinated with RDS: old servers fail on new connections until restarted. Changing `SECRET_KEY` logs out all carts.

## 20. Load balancer health check: shallow `/health`, plus alarms (chosen)

**Decision:** The load balancer checks **`/health`**, which answers "ok" whenever the app process runs, without touching the database. Auto Scaling uses the load balancer's result (§1), so a server whose app process is dead is removed and replaced. Database problems and servers that can't reach the database are covered by **CloudWatch alarms** (Operations item), not by the health check.

### Facts that shaped it

- `/health` in `app.py` never contacts the database. Every other store page runs a query. We can't add routes.
- An unhealthy server stops receiving customers and is replaced by Auto Scaling (a few minutes). If **all** servers are unhealthy, the load balancer sends to all of them anyway.
- Multi-AZ failover (§7) makes the database unreachable for ~1–2 min, then fixes itself.

### The two failures

| | a. database down (all servers affected) | b. one server can't reach the DB (others fine) |
|---|---|---|
| **Shallow (chosen)** | Servers stay "healthy". Errors for ~1–2 min. Multi-AZ fixes it, and the store works again immediately. | The server stays "healthy", so its share of customers gets errors until Khalid, alerted by an alarm, terminates it or fixes the setting. |
| **Deep (`/`)** | All servers unhealthy, so Auto Scaling replaces all of them. The DB recovers while servers are still restarting, so the outage gets longer. | Removed and replaced automatically. |

### Why shallow: business reasons

1. **It never makes a database outage worse.** A database outage can happen at any time, including a Ramadan night with nobody watching. Deep would turn a 2-minute failover into a longer outage of the whole store.
2. **Deep's gain in b is small:**
   - b mostly happens at deploy or config-change time (wrong password, bad setting), when someone is already watching (see the post-deploy check in §19).
   - When the cause is shared (a wrong stored parameter), replacement doesn't fix it: the new server starts broken too.
3. **What the health check is for:** telling a broken *server* apart from working ones. A database problem isn't a server problem, and no action on servers fixes it. Database health belongs to alarms + Multi-AZ.

### Arguments we considered and rejected

| Argument | Why it doesn't hold |
|---|---|
| "Every page needs the DB, so the health check must check the DB" | Customers see errors during a DB outage with either option. The health check can only remove or replace servers, and neither helps when the DB is down. |
| "Deep, with a longer failure threshold so short blips don't trigger replacement" | Narrows the problem but doesn't remove it: any DB outage longer than the threshold still causes mass replacement, and a longer threshold also slows the detection of b. |

### Requirement created for Operations

- **An alarm on error responses (5xx) is required.** It's shallow's cover for situation b.
- An alarm on the database's state, so Khalid knows a failover happened.

### Phase 2 settings & live failure-test verification (2026-12-08)

- **Configured:** ALB checks `/health` every **`10 s`**, timeout `5 s`, healthy/unhealthy thresholds `2/2`, with Auto Scaling Group ELB health checks enabled.
- **Verified live (stop-a-server tests on `https://d3tpjv12mjgmtd.cloudfront.net`):**
  - Run 1: `31 s` ALB drain while the surviving server stayed `HTTP 200` (`0.24–0.36 s`).
  - Run 2: **`19 s` ALB drain** (`17:27:36 → 17:27:55`, only 3 × `502` + 2 timeouts; `0` errors after) and **`76 s` (`1 min 16 s`)** full Auto Scaling EC2 replacement (`ip-10-0-23-165` live at `17:28:52`); cart survived server switch and checkout completed with **0 lost orders**.

## 21. Backup retention: 35 days (chosen)

**Decision:** RDS automated backups kept for **35 days** (the maximum RDS allows). Point-in-time restore to any second in that window.

### Facts

- Must-have #5: daily backups, no human action, restore to an earlier point in time. RDS automated backups do this: daily backup + change logs.
- Retention: 1–35 days. 35 is AWS's limit. Older states need manual snapshots (kept until deleted).
- The live database keeps all orders forever. Retention only decides how far back the database can be rebuilt **as it was**, to recover data damaged or deleted by mistake. A restore creates a new database; nothing is overwritten.
- Cost: ~nothing for any value, because the data is a few MB (*free allowance to confirm in the calculator*).

### Why 35: business reason

The window must cover the **longest gap between a data mistake and someone noticing it**. In this business, that's an order deleted or damaged by mistake that nobody notices until the customer complains the parcel never arrived:
**international shipping (2–4 weeks) + the customer noticing and complaining + the complaint being read** ≈ up to 5 weeks. Since the cost is the same, take the maximum.

### Accepted gap

A mistake noticed after more than 35 days can't be undone from automated backups. Accepted. If needed later, add manual snapshots (e.g. monthly).

### Still open

- Retention of the cross-Region backup copy (§9). Same logic, tiny cost; set at build.

## 22. Photos: same names, long CloudFront cache, automatic invalidation by Lambda (chosen; revised 2026-12-02)

**Decision:**
- Photos keep their current names (`acc-001.jpg` …, stored in `products.image`) under `images/` in S3. To replace a photo, Khalid **uploads the new file with the same name**. **No SQL for Khalid.**
- **CloudFront cache: long (1 year). Browser cache: 1 hour.**
- **An S3 upload to `images/` triggers a Lambda** that invalidates that photo in CloudFront. Optionally it confirms to Khalid by SNS.
- **Required: an alarm on Lambda errors** (Operations). Manual invalidation is the fallback.

### Facts

- The page builds each photo address as `IMAGE_BASE_URL/<name from the database>`. The store has no photo upload and no product admin page, so photos are uploaded to S3 by hand.
- 30 photos, 0.6 MB. Pages aren't cached (§4).
- CloudFront and browsers keep copies by address. A file replaced under the same name shows the old version until the copies expire or are invalidated. Invalidation clears CloudFront only, not browsers.
- First 1,000 invalidation paths a month are free. Lambda's free allowance covers a few runs a month. CloudFront doesn't charge for keeping cached copies.
- CloudFront can evict rarely requested files before their cache time runs out, so a long cache doesn't guarantee a nearby copy.
- S3 event notifications → Lambda → CloudFront invalidation uses only allowed services.

### How a photo change plays out

Khalid uploads the new `acc-001.jpg` → S3 triggers the Lambda → CloudFront's copy is invalidated within minutes. New visitors see the new photo within minutes; returning visitors within 1 hour (their browser copy). A wrong photo is fixed the same way: upload the right one.

### Why: business reasons

1. **Should-have #4 (photos load quickly abroad):** with a long cache, each CloudFront location keeps its copy, so far more visitors abroad get photos from nearby. Even a fetch from S3 goes over AWS's own network through CloudFront.
2. **No step for Khalid to forget.** The invalidation is automatic, so a long cache doesn't mean long stale photos.
3. **Changes still show quickly:** minutes for new visitors, at most 1 hour for returning ones.
4. **Costs ~nothing.**

### What the cache time now means

It's the **worst-case stale time if the Lambda fails and nobody notices**. The Lambda-error alarm is what makes 1 year acceptable: a failure is reported, and Khalid invalidates by hand.

### Options rejected

| Option | Why not |
|---|---|
| Same names, 1-day cache everywhere | A wrong photo stays visible up to a day, and Khalid can't shorten it for browsers. |
| Same names, 1-hour cache everywhere (chosen first, then revised) | More first fetches from S3 abroad at ~300 visitors/day, which weakens should-have #4. |
| CloudFront 1 day + browser 1 hour + manual invalidation | Good, but relies on Khalid remembering. A forgotten step leaves an old photo up to a day. The Lambda removes the step and allows a longer cache. |
| Long cache + manual invalidation | A forgotten invalidation leaves the old photo for everyone for up to a year. |
| New name per version + database edit | Immediate, but each change needs a hand-written SQL command. A missing `WHERE` breaks every product's photo. |
| "The Lambda makes the change certain" | It can fail (permissions, errors). That's why the error alarm is required. |

### Scoring note

The Lambda isn't one of the listed should-have/stretch features, so it earns no "extra features" points directly. It counts toward should-have #4 and the architecture score.

### Phase 2 verification (2026-12-08)

- **Deployed and verified:** S3 `images/` objects uploaded with `Cache-Control: max-age=3600` (browser cache); custom CloudFront cache policy (`dar-al-oud-photos-1yr`) set to `31536000 s` (1 year) for `/images/*`; S3 `ObjectCreated` event triggers `dar-al-oud-cloudfront-invalidate` Lambda (IAM scoped strictly to `cloudfront:CreateInvalidation` on distribution `E12CBJC0IFDDSY`), which automatically created a CloudFront invalidation within **~5 seconds** of upload; error alarm `dar-al-oud-photo-lambda-errors` active on `dar-al-oud-ops`.

## 23. Cutover: minutes of downtime, "we're moving" page, rehearsed beforehand (chosen)

**Decision:**
- **Target downtime: minutes** (~5–15, as estimated in §3), off-season (well before Ramadan and Hajj).
- **During and after the switch, the office PC shows one static page:** "We're moving, back in a few minutes". It's a plain HTML file served by a tiny web server; the store's code is untouched. It stays up until the old address has expired everywhere.
- **The full AWS setup is built and rehearsed days before,** so the day itself only repeats tested steps.

### Why: business reasons

1. **Minutes is enough.** Lost sales ≈ SAR 30–95 even at peak rate, and much less off-season, which is when we migrate.
2. **The page tells customers to come back,** instead of a "can't connect" error that looks like the shop is gone. It's as safe as stopping the store: no order can land in the old database.
3. **Risk is handled by rehearsal, not by a long window.** Everything except the final load and the address switch is tested before the office PC is touched.

### Options rejected

| Option | Why not |
|---|---|
| Q1: near zero (office PC forwards requests to AWS) | Needs a proxy on the office PC, set up, tested and kept on until the old address expires everywhere. It saves only a few minutes of downtime. |
| Q1: a planned window of hours | The extra room for checks isn't needed when everything is rehearsed beforehand. Keep it as the fallback if the rehearsal shows problems. |
| Q2: store stopped ("can't connect") | Equally safe, but customers may think the shop is gone. |
| Q2: store left running during the switch | Orders after the export exist only in the old database. Devices with the old address keep sending customers there. Copying orders by hand means colliding order numbers and items sold twice. Gains only a few riyals of sales. |

### Sequence (derived from §3 and this decision; to review)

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

### Rollback rule

- **Check fails before step 5:** restart the office store. Nothing is lost, and we try again another day.
- **Problem after step 5:** point the address back to the office and restart its store. Any orders taken on AWS in the meantime (a handful) are copied back by hand.

### Still open

- **The real switch needs the client's domain on CloudFront,** which requires a certificate for that domain (no ACM in the sandbox). In the hackathon we use the `*.cloudfront.net` address (§4). For the real client, check how the certificate is provided (CloudFront supports ACM or IAM-uploaded certificates; *to verify*).

## 24. Alerts: what fires and who gets it (chosen)

**Decision:** All alerts are emails through SNS. Two lists: **Khalid** (technical) and **Abu Khalid + Khalid** (business emergencies).

| Alert | Fires when | Khalid | Abu Khalid |
|---|---|---|---|
| **Store down** | healthy servers behind the load balancer = 0 | ✔ | ✔ |
| Beanstalk environment health | environment turns red (Severe/Degraded) | ✔ | |
| Error pages | many 5xx responses (§20: covers one server unable to reach the DB) | ✔ | |
| Database event | RDS failover / unavailable (§20) | ✔ | |
| Photo Lambda failing | Lambda errors (§22) | ✔ | |
| **Spending** | AWS Budgets limit passed (limit: Cost section) | ✔ | ✔ |

### Why: business reasons

1. **"Store down" = all servers unhealthy.** A single failure is repaired by Auto Scaling on its own. If every server is unhealthy, nothing automatic can fix it, so a human must act.
2. **Beanstalk's health signal goes to Khalid only.** It combines several signals but can turn red during deploys. Khalid is usually the one deploying, so he expects it. Abu Khalid would get a false emergency on every deploy and learn to ignore alerts. *No documented way to exclude deploys was found, so it's all-or-nothing.*
3. **Abu Khalid gets the store-down alert as the backup.** It's an extreme emergency. If Khalid is unavailable (sick, travelling), Abu Khalid can call the trusted person Khalid named in advance. → *Hand-over item: Khalid names that person and writes down their contact.*
4. **Abu Khalid gets the spending alert** because he runs the business and decides whether spending is acceptable. Khalid gets it too: a sudden jump can mean a bot flood or a bug (§8), which he must act on.
5. **Technical alerts go to Khalid only,** so the owner isn't bothered with things he can't act on.

### Rejected

| Option / argument | Why not |
|---|---|
| "Beanstalk health is obvious" | Not a reason, and it causes false alarms during deploys. |
| Everything to Khalid only | No backup if Khalid is unavailable during an outage. The owner wouldn't see spending. |
| Everything to both | Floods Abu Khalid with alerts he can't act on, including false ones during deploys. |

### Still open

- Thresholds at build: 5xx count/period, budget limit (Cost section).
- Khalid names the trusted contact for Abu Khalid.

## 25. What goes into the cost comparison (chosen)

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

### Rejected

| Argument | Why not |
|---|---|
| Count the internet line as a saving | The shop still uses it. A judge could catch the inflated saving. |
| Khalid's time drops to zero ("he might never check") | Contradicts the alerts (§24), the yearly DR rehearsal (§9), deploys and photo changes. |
| "We saved you SAR 18,000" | The outage happened once. It's a risk removed, not a yearly saving. |

### Still open (needs the Pricing Calculator; Region not yet given by the organizers)

- AWS yearly total: always-on vs demand-driven parts; On-Demand vs 1-year commitment (EC2 Savings Plan; RDS discounted through Reserved Instances, *to verify*; price a base plan + a possible second plan, check each plan's term).
- Spending limit for the Budgets alert = expected monthly bill + margin.
- Confirm max 5 servers: worst case, 5 servers for a month.

## 26. Pricing Calculator results (2026-12-03)

**Region used:** US East (N. Virginia), as a stand-in until the organizers assign one (Region choice to revisit: cheapest vs closest vs Saudi data rules). Prices exclude free tiers. Export: `My Estimate.csv`; variant notes: `estimates.txt`. 1 USD = 3.75 SAR.

### On-Demand estimate (saved)

| Service | Inputs | Monthly |
|---|---|---|
| EC2 | 2 × t4g.micro, gp3 8 GB each | $13.54 |
| RDS MySQL | db.t4g.micro Multi-AZ DB instance, gp3 20 GB, 5 GB extra backup, Database Insights off | $28.43 |
| Application Load Balancer | 1 ALB, 3 GB processed, 0.1 req/s | $16.45 |
| Public IPv4 | 5 in-use (2 app servers + 3 for the ALB) | $18.25 |
| CloudFront | pay-as-you-go, 10 GB, 270,000 HTTPS requests | $1.45 |
| S3 | 1 GB, 100 PUT, 10,000 GET | $0.03 |
| CloudWatch | 6 alarms, 1 GB logs | $1.10 |
| SNS | 1,600 emails (≈1,500 order emails + 100 alarms) | $0.01 |
| **Total** | | **$79.27/month = $951/year ≈ SAR 3,567/year** |

Calculator matched our hand calculation on every line. Database Insights (Advanced) was on by default and added $18.25/month; we turned it off (alarms use free basic metrics).

### Commitment options (always-on part only)

| Plan | EC2 + disks | RDS + storage | Total/month | SAR/year | Saved |
|---|---|---|---|---|---|
| On-Demand | $13.54 | $28.43 | $79.27 | 3,567 | — |
| 1 yr no upfront: Compute SP + RDS Reserved | $10.19 | $22.08 | $69.56 | 3,130 | SAR 437 (12%) |
| 1 yr cheapest: EC2 Instance SP + RDS all upfront ($190) | $9.02 | $20.90 | $67.21 | 3,024 | SAR 543 (15%) |
| 3 yr cheapest: EC2 Instance SP + RDS all upfront ($399) | $6.54 | $16.15 | $59.98 | 2,699 | SAR 868 (24%) |

- Discounts are 27–57% on EC2 and RDS, but only 12–24% on the total: $37.29 of the bill (ALB, IPv4, CloudFront, S3, CloudWatch, SNS) can't be committed.
- Compute SP vs EC2 Instance SP (1 yr): $1.17/month apart. Compute SP stays valid if we fall back to t3 or change size.
- **Cost of the On-Demand trial (§5):** ≈$9.71/month more than the 1-yr no-upfront plan, so 1–3 months cost **$10–29 (SAR 36–109)**. Supports §5: the trial is cheap.
- Not priced: Database Savings Plans (whether db.t4g.micro qualifies is still unknown), RDS 3-yr no upfront.

### Rejected alternatives, priced

| Alternative | Monthly | vs our choice |
|---|---|---|
| t3.micro instead of t4g.micro (EC2) | $16.46 | +$2.92 (ARM saves 18%) |
| Private app servers + 1 NAT Gateway (4 IPv4 $14.60 + NAT $33.08) | $47.68 | +$29.43 (+SAR 1,324/yr), and the single NAT is a SPOF for booting new servers |
| Private app servers + Regional NAT across 3 AZs (4 IPv4 $14.60 + NAT $98.78) | $113.38 | +$95.13 (+SAR 4,281/yr), more than the whole bill |

Answer to "why are app servers in public subnets?" (§16): the safe private alternative costs more than everything else combined.

### CloudFront: pay-as-you-go in the numbers, Free flat-rate plan as an option

- Estimate uses **pay-as-you-go ($1.45)**. Footnote: the permanent CloudFront free allowance (1 TB + 10M requests/month) makes the real bill $0; the calculator does not subtract it.
- **Free flat-rate plan ($0)** mentioned as an option: 1M requests + 100 GB/month (we estimate 270,000 and 10 GB); overages not billed; includes AWS WAF (5 rules) and DDoS protection, which would cover the bot-flood gap (§5.13 of the report). Paid tiers: Pro $15, Business $200, Premium $1,000.
- To check before relying on the Free plan: whether ordinary path invalidations work on it (§22 depends on them); AWS says accounts on the AWS Free Tier can't use flat-rate plans.
- WAF isn't on the allowed list but comes bundled with CloudFront (allowed); we treat it as acceptable.

### Business case with final numbers

| | Today / year | AWS On-Demand | AWS after 1-yr commitment |
|---|---|---|---|
| PC + electricity | SAR 1,980 | — | — |
| Khalid's time | SAR 6,000 | SAR 600–1,200 | SAR 600–1,200 |
| AWS bill | — | SAR 3,567 | SAR 3,024–3,130 |
| **Total** | **SAR 7,980** | **SAR 4,167–4,767** | **SAR 3,624–4,330** |
| **Saving** | | **40–48%** | **46–55%** |

Internet line excluded on both sides (§25). Outage risk (SAR 18,000 last Ramadan) shown separately as a risk, not a saving.

### DR (§9) and worst case, priced (second Region stand-in: US East (Ohio))

Export: `My Estimate_extended.csv` (groups "DR B", "DR C", "worst case"); notes: `other_estimates.txt`.

| Scenario | Items | Monthly | SAR/year |
|---|---|---|---|
| **DR B: data copies (chosen)** | Photo copy in S3 Ohio $0.02 + replicated RDS backups 5 GB $0.48 + transfer to Ohio 1 GB $0.03 | **$0.52** | **≈ 23** |
| DR C: running DB copy (upgrade) | Read replica db.t4g.micro Single-AZ $11.68 + gp3 20 GB $2.30, + B's photo copy and transfer $0.05 | **$14.03** | **≈ 631** |
| DR C with 1-yr Reserved replica | $8.47 + $2.30 + $0.05 | $10.82 | ≈ 487 |
| Worst case: 5 servers all month | +3 t4g.micro On-Demand $20.32 + 3 public IPv4 $10.95 = +$31.27 | **$110.54** in total | — |

- B is cheaper than our §9 guess ($1–3); C is a bit under the guess ($15, SAR 675). §9's argument still holds: C costs SAR 631 every year against a one-off ~SAR 750 worst-case loss.
- If C replaces B, B's backup copies could be dropped; keeping both adds $0.48.
- The 1b calculator entry uses Nodes 0 with leftover defaults (db.m4.10xlarge, 100 GB gp2); the price is only the 5 GB backup line. Clean the defaults before sharing the link.

### Still open
- Spending limit for the Budgets alert (normal $79.27, worst case $110.54).
- ~~Order-email mechanism (stretch #4)~~ decided in §28: notifier on the app servers, $0.
- Region revisit (main and DR).

## 27. Decisions of 2026-12-03 (second session): Region, §5 final, §9 target, §14 revision, alerts, nano

### 27.1 Region: UAE main, Frankfurt DR, move to the AWS Saudi Region later (chosen)

**Decision:** The real store runs in **Middle East (UAE), me-central-1**. DR copies (§9 option B) go to **Europe (Frankfurt)**. When the **AWS Saudi Arabia Region** offers every service we use, the store moves there (adoption path / next steps). The hackathon sandbox still uses whatever Region the organizers assign.

**Region prices (calculator, 2026-12-03, `estimates_regions_prices.txt`):**

| Region | EC2 | RDS | ALB | IPv4 | CloudFront | S3 | CloudWatch | SNS | **Monthly** | AWS SAR/year | Saving vs today |
|---|---|---|---|---|---|---|---|---|---|---|---|
| N. Virginia / Ohio | 13.54 | 28.44 | 16.45 | 18.25 | 1.45 | 0.03 | 1.10 | 0.01 | **79.27** | 3,567 | 40–48% |
| Bahrain | 16.17 | 33.84 | 20.27 | 18.25 | 1.45 | 0.03 | 1.23 | 0.01 | **91.25** | 4,106 | 34–41% |
| **UAE (chosen)** | 16.44 | 33.84 | 20.63 | 18.25 | 1.45 | 0.03 | 1.23 | 0.01 | **91.88** | **4,135** | **33–41%** |

CloudFront is priced by where viewers are, not where the origin is, so $1.45 is kept for every Region (the calculator shows the Gulf as "not available" because it lists CloudFront by edge region, not origin).

**Why, business reasons:**
1. **Customers asked for speed.** The brief: customers abroad want a store that "loads quickly, especially during Ramadan and Hajj", and slide 9 asks for page load time. Pages (not photos) come from the servers, and the UAE is closer than US East to Saudi Arabia, Egypt, Turkey and Indonesia. *No verified latency figures: we say "closer", not "X ms faster".* Cost: +$12.61/month ≈ **SAR 568/year**; the saving vs today stays 33–41%.
2. **The DR plan works from the UAE.** RDS automated-backup replication (§9 B) is **not supported from Bahrain at all**; from the UAE it goes **only to Frankfurt** (AWS table, verified). So Bahrain is out, and the DR Region is Frankfurt.
3. **Closes the "notice" gap for free.** CloudFront metrics and alarms always live in N. Virginia (verified). With the store in the UAE, a CloudFront error-rate alarm still fires when the UAE fails (§27.4).
4. **Vision 2030 story:** the store moves into the Kingdom when the **AWS Saudi Arabia Region** (scheduled launch window announced for **December 2026**, 3 Availability Zones, $5.3 billion investment, planned `me-central-2` — still in development and not yet generally available as of 8 December 2026) offers our services. Moving is a rebuild from the same written guide the yearly DR practice run trains.

**Saudi PDPL cross-border compliance (verified against SDAIA regulation):**
- Under **Saudi PDPL Article 29** and SDAIA's *Regulation on Personal Data Transfer Outside the Kingdom*, any cross-border transfer (cloud hosting, offshore backups, SaaS/AI APIs) requires: (1) no prejudice to national security or vital interests, (2) a permitted purpose (e.g., fulfilling a customer contract), (3) **data minimization**, and (4) an approved legal mechanism — either an **SDAIA Adequacy Decision** or **Appropriate Safeguards** (specifically **unmodified SDAIA Standard Contractual Clauses (SCCs)**, e.g. Controller-to-Processor C2P, Binding Common Rules, or SDAIA accreditation) **plus a documented Transfer Risk Assessment (TRA)** for continuous safeguard-based transfers.
- **How Dar Al-Oud complies:**
  - *AI layer (zero PII transferred):* `adviser.py` reads only the `adviser_orders` SQL view (`id, country, total_sar, status, created_at`; MySQL denies `customer_name` and `email`), `translate_products.py` reads only public catalog rows, Bedrock Guardrail `v3` blocks `Email`/`Phone`/`Address`, and AWS Bedrock guarantees prompts/completions are not stored or used for training.
  - *Transactional & DR layer (`orders`, `notifier.py`, Frankfurt DR backups):* Because UAE hosting (`me-central-1`, or sandbox `us-east-1`) and Frankfurt (`eu-central-1`) DR backups cross Saudi borders, production go-live requires executing **unmodified SDAIA C2P SCCs** via the AWS Data Processing Addendum (DPA), completing a brief **Transfer Risk Assessment (TRA)**, adding a concise Arabic/English checkout privacy notice, and migrating primary RDS + Bedrock to the **AWS Saudi Arabia Region** once live.

**Rejected:**

| Option | Why not |
|---|---|
| N. Virginia main | A failure there also kills the CloudFront alarm; far from every customer. |
| Ohio main, N. Virginia DR | Cheapest, no rework, closes the alarm gap. Loses on the customers' stated need (speed) and on the local story ("why are a Madinah shop's servers in America?"). |
| Bahrain main | Cheaper than the UAE by $0.63/month, but RDS backup replication isn't supported from Bahrain, so §9 B fails. |
| AWS Saudi Region now | Not confirmed live; not in the backup-replication table; prices and launch services unknown. |

**Still open:** re-price in the calculator for the UAE: commitment plans, worst case (5 servers), DR B and C with Frankfurt. The 3 AZs (§6) are available in the UAE (me-central-1 launched with 3 AZs, *to confirm in the console*).

### 27.2 §5 final: start On-Demand, commit after measuring (chosen)

**Correction:** the 1-year **no-upfront** plans have no starting bill, so "avoid a big bill at the start" is not an argument. Only the cheapest plan has an upfront ($190 for the database).

**What the client is told:** *"We run 1–3 months without commitment to measure real usage, through Ramadan, then set the plan to the size the store actually needs. The measurement costs at most SAR 109."*

- Trial cost vs 1-year no upfront: $9.71/month → 1 month SAR 36, 3 months **SAR 109** (vs cheapest 1-year: SAR 136). *us-east-1 figures; re-price for the UAE.*
- The commitment it avoids guessing: about **$311/year (SAR 1,166)** (server plan $8.91 + database reservation $17.01 per month), owed even if he stops. The database reservation is tied to the instance size.
- The trial doesn't raise the discount rate. It avoids committing to the wrong size and can **reveal a smaller one** (t4g.nano, §27.6). Real Ramadan data also makes a 3-year plan defensible (SAR 868/year saved vs SAR 437–543 for 1-year).

### 27.3 §9 target recovery time: 4 hours, with free parts ready in Frankfurt (chosen)

**Target:** store back within **4 hours**, with **minutes of orders lost**.

| Part | Time | How |
|---|---|---|
| Notice | ~15 min | CloudFront error-rate alarm in N. Virginia (§27.4) |
| Wait (X) | 1 h | Most Region problems are partial and short. Starting too early means moving orders back afterwards (a second migration with downtime). |
| Rebuild | ~1–2 h | Estimate; replaced by the measured time from the yearly practice run |
| Margin | rest | |

- Business check: 4 h at the peak ≈ SAR 1,500, once, in a rare event. C costs SAR 631 every year (us-east-1 price) and saves only part of that. B still wins.
- "Minutes of orders" is not verified: AWS gives no lag figure, only that copies start "as soon as they are ready". The practice run measures it.

**Rule: everything free sits ready in Frankfurt; paid parts are created only during recovery.**

| Needed for the rebuild | Fix | Cost |
|---|---|---|
| Secrets (Parameter Store is per Region: *implied by per-Region limits, not stated*) | Same SecureString parameters created in Frankfurt now, incl. the CloudFront secret header (§4). Guide: "when a secret changes, update both". Practice run checks they match. | $0 |
| App bundle (Beanstalk bucket is per Region, verified) | Beanstalk application created in Frankfurt; each new version uploaded there too, no environment running | cents |
| Network, security groups, DB subnet group | Created in Frankfurt now | $0 (no NAT, no servers) |
| Photo-refresh Lambda | Not needed during an outage (photos still served); Khalid invalidates by hand if a photo changes mid-outage | $0 |

All console work: no CloudFormation, no Route 53.

### 27.4 Alerts added to §24 (chosen)

> **UAE amounts in §27.8:** `$105` (forecast and actual, 80% of `$129` ceiling) and `$129` (100%, above DR-included 5-server worst case `$128.12`) replace `$90` and `$111` below. (In the Phase 2 sandbox, a `$30` budget with Actual alerts at 20%/50%/80%/100% protects the `$40` freeze / `$50` team cap.)

| Alert | Fires when | Khalid | Abu Khalid |
|---|---|---|---|
| Budget: **forecast > $90** | AWS predicts the month ends above $90. Needs ~5 weeks of history (verified), so silent in month 1 | ✔ | ✔ |
| Budget: **actual > $90** | Once per month, when spend so far passes $90 (usually near month end) | ✔ | ✔ |
| Budget: **actual > $111** | Spend passes our own worst case (5 servers, $110.54): something we didn't design for, e.g. a bot flood | ✔ | ✔ |
| **More than 2 servers** | Load balancer healthy-server count > 2 for 15 min (same free metric as "store down") | ✔ | |
| **Store down from outside the Region** | CloudFront 5xx error rate high (alarm in N. Virginia) | ✔ | ✔ |

- **Why $90 (us-east-1; UAE amounts $104 / $128 in §27.8):** $79.27 + $10.73, and one extra server all month costs ~$10.42 (instance + disk $6.77, IPv4 $3.65). "The bill now holds about one extra server." *Amounts are us-east-1: re-derive for the UAE after re-pricing (expected bill + one server's month).*
- **Why the budget can't catch a 3rd server:** a 3rd server costs ~$0.34/day; a 3-day spike adds ~$1. Budget data updates up to 3 times a day (verified); actual alerts fire once per period (verified).
- **Why a 3rd server is worth a look:** our estimate says it should never be needed (§14), so it means a bug, bots, or the estimate is wrong. Technical check → Khalid only. A deploy that briefly adds servers can trigger it; Khalid is usually the one deploying (same reasoning as §24).
- **Server-count options rejected:** Beanstalk email notifications (AWS: scaling events don't trigger them); Beanstalk `Instances*` metrics (charged as custom metrics); Auto Scaling launch emails (one per server incl. replacements and the failure test; "best effort"); Auto Scaling group metrics (free once enabled, but on the group Beanstalk manages; not verified that Beanstalk leaves the setting alone).
- Budget alerts without actions are free (verified). New alarms: $0.10/month each.

### 27.5 §14 revised: thresholds 40% / 20%, option A for the 10× question (chosen)

- **Correction to §14 reason 2.** Paying for CPU above the baseline costs **$0.040 per vCPU-hour**; getting the same vCPU from extra t4g.micro servers costs **$0.071** (5 servers × $0.0143/h, each giving 0.2 vCPU free). Bursting is cheaper, so the threshold can't be justified by cost. Details: `docs/scaling-explainer.md`.
- **New basis: speed and safety.** If one of 2 servers dies, the survivor's CPU doubles. Each server should stay below about half of "too busy". **Scale up at average CPU > 40% for 5 min; scale down below 20%** (flapping check: 20% × 1.5 = 30% < 40%). 40% is a common starting point, *not an AWS figure*; the load test replaces it with the CPU level where pages start to slow.
- **Option A for the must-have "capacity is added at 10×":** at 10× (≈1.7 requests/s) each server runs at ~0.5% CPU, so no rule fires. The 2-server floor is sized to carry 10× with room to spare; automatic scaling covers traffic far beyond the estimate, an expensive page or a bug. The load test pushes past the threshold to show it firing. *Fallback if a judge insists on the literal wording: scale on store-wide request count (adds servers that serve no one, climbs to the max; ~$2 per Ramadan).*
- Trade-off accepted: the load test must push ~266 requests/s for the store (vs ~66 at 10%) to show scaling.
- Cooldown 360 s, 5-min periods: unchanged.

### 27.6 t4g.nano: ruled out by Phase 2 memory measurement (updated 2026-12-08)

- t4g.nano: 2 vCPU, **0.5 GiB**, 5% baseline (verified). Saving ≈ **$7.44/month (≈ SAR 335/year)** in UAE (§27.8); disks and IPv4 unchanged.
- **CPU is not the limit:** peak ≈ 0.5% CPU vs a 5% baseline, so nano doesn't make scaling fire either.
- **Memory is the limit (measured live, 2026-12-08):** `free -m` on live `t3.micro` (AL2023 Python 3.12, OS + Beanstalk + 5 Gunicorn workers, before adding `notifier.py` and `adviser.py`) measured **`394 MiB` used / `916 MiB` total** (`373 MiB` available, `0` swap). A `512 MiB` `t4g.nano` (~450 MiB usable RAM) would sit dangerously close to OOM-kill once `notifier.py` and `adviser.py` also run. One hour of OOM worker kills in Ramadan (~SAR 375) costs more than a full year of `nano` savings (SAR 335).
- **Decision:** Keep **`t4g.micro`** (`1 GiB`) for production. Revisit `t4g.nano` only if Gunicorn workers are intentionally cut and re-measured under load.

### 27.7 Vision 2030 (slide 8)

| Pillar | What the project does | Figure (*from news/analysis sites; check on vision2030.gov.sa*) |
|---|---|---|
| Thriving Economy: digital transformation of small businesses | A family shop runs on the cloud for ~SAR 4,100/year, cheaper than today | SME share of GDP: ~20% → 35% target by 2030 (22.9% in 2024) |
| Vibrant Society: pilgrims and visitors | Pilgrims keep ordering after going home; the store stays up at Ramadan and Hajj peaks | 30 million Umrah visitors by 2030 (16.9 million foreign in 2024) |
| Ambitious Nation: local skills and jobs | Khalid becomes a cloud-capable local engineer; the design and guide can be reused by other Madinah shops | — |
| Data in the Kingdom | Plan moves to the AWS Saudi Region | AWS investment announced: $5.3 billion |

### 27.8 UAE prices (calculator, 2026-12-03, `estimates_UAE.txt`, export `My Estimate(2).csv`): these replace §26 for the slides

**Normal month, On-Demand: $91.88** (EC2 $14.89 + disks $1.55; RDS $27.74 + storage $5.58 + backup $0.52; ALB $20.63; IPv4 $18.25; CloudFront $1.45; S3 $0.03; CloudWatch $1.23; SNS $0.01). Can't be committed: $41.60 (ALB, IPv4, CloudFront, S3, CloudWatch, SNS) + disks and DB storage.

**Commitment options (always-on part):**

| Plan | EC2 + disks | RDS + storage/backup | Total/month | SAR/year | Saved/year |
|---|---|---|---|---|---|
| On-Demand | $16.44 | $33.84 | **$91.88** | 4,135 | — |
| 1 yr no upfront: Compute SP + RDS Reserved | $13.81 | $26.10 | **$81.51** | 3,668 | SAR 467 (11%) |
| 1 yr cheapest: EC2 Instance SP + RDS all upfront ($226) | $10.89 | $24.93 | **$77.42** | 3,484 | SAR 651 (16%) |
| 3 yr cheapest: EC2 Instance SP + RDS all upfront ($479) | $7.97 | $19.41 | **$68.98** | 3,104 | SAR 1,030 (25%) |

- Compute SP vs EC2 Instance SP (1 yr): $2.92/month apart in the UAE (vs $1.17 in us-east-1). Compute SP only matters if we leave the t4g family (t3 fallback); the trial settles that before committing, so the Instance SP becomes the better choice. *An EC2 Instance SP covers every size of one family in one Region, so a switch to t4g.nano stays covered (general knowledge, not re-checked).*
- **Trial cost (§27.2), UAE:** $10.37/month vs 1-yr no upfront → 1 month SAR 39, **3 months SAR 117** (SAR 163 vs the cheapest 1-yr). Commitment avoided: ($12.26 + $20.00) × 12 = **$387/year ≈ SAR 1,452**.
- **t4g.nano (§27.6), UAE:** $0.0051/h, exactly half of micro → 2 servers $7.45 vs $14.89 = **$7.44/month saved ≈ SAR 335/year**.

**Worst case (5 servers all month):** +3 × t4g.micro $22.34 + 3 disks ≈ $2.33 + 3 IPv4 $10.95 = **+$35.61 → $127.49/month** (calculator: EC2 group $24.66 incl. disks).

**DR (second Region: Frankfurt):**

| Scenario | Items | Monthly | SAR/year |
|---|---|---|---|
| **DR B (chosen)** | S3 photo copy $0.03 + replicated RDS backups 5 GB $0.515 + transfer UAE→Frankfurt 1 GB $0.085 | **$0.63** | **≈ 28** |
| DR C, On-Demand | Replica db.t4g.micro Single-AZ $13.87 + gp3 20 GB $2.74 + photo copy & transfer $0.12 | **$16.73** | **≈ 753** |
| DR C, 1-yr Reserved no upfront | $9.20 + $2.74 + $0.12 | $12.06 | ≈ 543 |
| DR C, 1-yr all upfront ($104) | $8.67 + $2.74 + $0.12 | $11.53 | ≈ 519 |

§9 still holds: C costs ≈ SAR 753 **every year**, about the same as one worst-case Region outage handled by B (≈ SAR 750, once, in a rare event).

**Budget alerts, UAE amounts (DR included; replace §27.4's us-east-1 amounts):**
- Normal month with Frankfurt DR B: `$91.88 + $0.63 = $92.51/month` (`SAR 4,163/year` AWS bill; **`SAR 4,763–5,363/year`** total including Khalid's time `SAR 600–1,200`, or ~**`$106–$119/month`** average all-in).
- One extra server all month = `$7.45 + $0.78 disk + $3.65 IPv4 ≈ $11.88` → normal + 1 extra server + DR ≈ `$104.39`.
- Worst case (5 servers all month) + DR B = `$127.49 + $0.63 = $128.12/month`.
- **Alerts (against a `$129` ceiling):**
  - Forecast > **`$105`** and actual > **`$105`** (~80% of `$129` ceiling; normal month + DR + 1 extra server).
  - Actual > **`$129`** (100% of `$129` ceiling; above our `$128.12` DR-included 5-server worst case).
- *(Sandbox override: `$30` monthly budget with Actual alerts at 20% / 50% / 80% / 100% to stay well below the `$40` freeze / `$50` team cap.)*

**Business case, UAE (DR B `$0.63/mo` = `SAR 28/yr` noted separately and in DR-included total):**

| | Today / year | AWS On-Demand | 1 yr no upfront | 1 yr cheapest | 3 yr cheapest |
|---|---|---|---|---|---|
| PC + electricity | SAR 1,980 | — | — | — | — |
| Khalid's time | SAR 6,000 | 600–1,200 | 600–1,200 | 600–1,200 | 600–1,200 |
| AWS bill (UAE + Frankfurt DR B) | — | 4,163 *(4,135 + 28)* | 3,696 *(3,668 + 28)* | 3,512 *(3,484 + 28)* | 3,132 *(3,104 + 28)* |
| **Total (incl. DR)** | **SAR 7,980** | **4,763–5,363** | **4,296–4,896** | **4,112–4,712** | **3,732–4,332** |
| **Saving** | | **33–40%** | **39–46%** | **41–48%** | **46–53%** |

Internet line excluded on both sides (§25). Outage risk (SAR 18,000 last Ramadan) shown separately.

## 28. Order email (stretch goal #4): a small notifier on the app servers, sending through SNS (chosen 2026-12-03; revised the same day)

**Decision:** A small script, the **order notifier**, runs as a second process on every app server, declared in our Procfile (`notifier: python notifier.py`). Every minute it emails Abu Khalid, through an **SNS topic** he subscribes to, **every order not yet emailed**, and records each one it sends in a table, `notified_orders`. The store's code is not changed. Cost: **$0 extra** (emails ≈ $0.01/month, already in the calculator estimate).

**Revised the same day (third session):** the first version kept only the last order number emailed and sent the orders above it. That can skip an order for good (first row of "Rejected"). The notifier now records every order it emails and sends any order missing from that record. Chosen over "only email orders older than 2 minutes" (second row of "Rejected").

### How it works
Every minute, on every server:
1. **Connect** to the database as the user `notifier`, with `wait_timeout = 120` for this connection (see "If a server dies mid-send" below).
2. **Find the orders not yet emailed:** every order with no row in `notified_orders`, oldest first, with its items (product, quantity, price), customer name, country, total and time.
3. **For each order: record, send, commit.**
   1. Insert its order number into `notified_orders`. The number is the table's primary key, so the database accepts it only once. If another server is recording the same order at that moment, this insert waits until that server finishes. If it committed, the insert is refused as a duplicate and this server skips the order. If its transaction was cancelled, the insert goes through and this server sends the order.
   2. Publish one SNS email for the order, with a short time limit on the call (about 10 seconds).
   3. Commit. Only now does the order count as emailed. If anything fails before this point (SNS error, database failover, crash), the record is cancelled with the transaction, and the next run sends the order.
4. Close the connection and wait a minute.

**Why no order can be missed:** an order that is still being saved (not yet committed) is invisible to the notifier, but it is not passed over. It has no row in `notified_orders`, so the next run finds it. The order in which checkouts finish no longer matters.

**If a server dies mid-send:** if it is stopped normally (as in the judge's test), its connection closes and its unfinished record is cancelled at once. If it loses power, the database is not told and keeps the record locked until the connection has been silent for `wait_timeout`, which is 8 hours by default in MySQL. Until then, the other servers wait on that order, give up after MySQL's 50-second lock wait, and try again every minute. With 120 seconds on the notifier's connection, the record is released within about 2 minutes and another server sends the order.

**Summary setting:** instead of one email per order, the notifier can send at most one email per hour (or per day) listing every order not yet emailed, and record them all. The send times in `notified_orders` show when the last email went out, so no scheduler service is needed.

### What changes, besides the script
- Procfile: one extra line. AWS: a Procfile can "specify one or more commands", and Elastic Beanstalk "monitors these processes and restarts any process that terminates".
- Database: the table `notified_orders` (order number as primary key, time sent). At cutover (§23), after the data load and before the store opens: create it, fill it with every existing order number so the 60 past orders count as handled, and **only then** give the `notifier` user access to it. The notifier cannot read the table before it is filled, so it can never email the past orders.
- Database user `notifier`: `SELECT` on `orders`, `order_items` and `products`; `SELECT` and `INSERT` on `notified_orders`. Nothing else: it cannot change or delete any row.
- Parameter Store: that user's password (SecureString), passed to the notifier like the store's own secrets (§19).
- IAM: the servers' role may also read that parameter and publish to the order topic, and nothing more.
- SNS: topic `dar-al-oud-orders`; Abu Khalid confirms his subscription once (AWS: "You must confirm the subscription before the email address can start to receive messages").

### Why: business reasons
1. **Abu Khalid sees the whole order on his phone** (items, customer, total) within about a minute, without logging into the orders page.
2. **$0 extra.** It runs on servers that already run all the time, and they are the only place that can already reach both the database (§17) and the internet (§16, public IPs).
3. **Never misses an order.** Any order missing from the record is sent on the next run, whatever order checkouts finish in and whatever happens to a server mid-send. The worst case is the same order emailed twice.
4. **It can't break the store.** It is a separate process; if it crashes, Beanstalk restarts it and the store keeps selling. A database failover (§7) only delays emails by a minute. Its database user can only read orders and add rows to its own table.
5. **Khalid can check it.** `notified_orders` shows when each order was emailed, so "did the email for order 73 go out?" has a one-line answer.
6. **Allowed by the brief:** the brief's own GenAI example is "a separate small tool … [that] saves them to the database, without changing the store's code".

### Downsides accepted
- **Every app server can read the notifier's password and publish to the order topic.** The password opens no data the store's own database user can't already read. A break-in on a server could send Abu Khalid fake order emails.
- **A rare duplicate:** a crash after the email is sent but before the commit sends that order again.
- **The record grows** by one small row per order (a few thousand a year), and each run checks all orders against it: milliseconds at this size. If it ever matters, the check can be limited to recent orders.

### Paid alternative: the same notifier on its own small server, ≈ $8.15/month (SAR 367/year)
t4g.nano $3.72 (UAE, $0.0051/h) + public IPv4 $3.65 + 8 GB disk $0.78, in an Auto Scaling group of exactly 1. It keeps the notifier apart from the store's servers and deploys. Not chosen: on the app servers it is already a separate process, and a store outage means there are no orders to report.

### Rejected (all checked against AWS or MySQL documentation, or prices)
| Option | Why not |
|---|---|
| **Remember only the last order number emailed, and send the orders above it** (this decision's first version) | Order numbers are handed out when an order is inserted, but an order becomes visible only when it is committed, after its items are saved (`checkout()` in `app.py`). If order 62 commits while order 61 is still being saved, the notifier emails 62, moves past 61 and never emails it. It takes two checkouts within milliseconds, so it is rare, but most likely at the Ramadan peak, and a missing email goes unnoticed. The lock in that version didn't help: checkouts never touch it. MySQL: "If a transaction that generated auto-increment values rolls back, those auto-increment values are “lost”", so numbers are taken before the commit. |
| Same, but only email orders older than 2 minutes | Safe only because gunicorn stops a request after 30 seconds (its default; §13 doesn't change it), so an order is committed or cancelled within about 30 seconds of getting its number. Raising that timeout later would silently bring the missed emails back. It also adds 2 minutes to every email. |
| Remember the last order number in Parameter Store | The same skipped-order problem. A database restore puts the orders back in time but not the number, so new orders that reuse numbers would be skipped. The servers would also need write access to Parameter Store. |
| Lambda triggered by the store's "Order … placed" log line (CloudWatch Logs subscription) | The store writes that line through Python logging, which goes to the error stream ("otherwise, sys.stderr will be used"). AWS: Beanstalk captures a process's standard output and error streams in **separate** log files, and by default streams only `web.stdout.log`. The line would not reach CloudWatch without extra log configuration. |
| A second Lambda inside the VPC to read order details | Needs a database login. IAM database login "requires … between 300 and 1000 MiB extra memory on your database"; our db.t4g.micro has 1 GiB in total. A password in the function's settings goes against §19. |
| Lambda inside the VPC + SNS VPC endpoint | Still needs a trigger (above). The endpoint costs $0.0121 per hour per AZ in the UAE (AWS price list) = **$8.83/month per AZ**. |
| Lambda on a timer | Needs EventBridge. The brief: "Every service below is enabled in your sandbox account; anything else is blocked." |
| DMS change capture → S3 → Lambda | Works without touching the servers, but needs binary-log settings (`binlog_format=ROW`, longer binlog retention), a replication instance billed every hour, and handling of change files: too much for one email. |
| Changing the store to send the email | Not allowed: the store may not be rewritten. |

### Facts checked
- MySQL, "Locks Set by Different SQL Statements in InnoDB": an insert "sets an exclusive lock on the inserted row", and "If a duplicate-key error occurs, a shared lock on the duplicate index record is set". A second insert of the same number is queued until the first transaction ends. If three or more servers wait on the same order and the first is cancelled, MySQL's own example ends in a deadlock between the waiters: MySQL cancels one, the other records and sends the order, and the cancelled one finds it recorded on its next run.
- MySQL 8.0 default: "interleaved lock mode (innodb_autoinc_lock_mode=2)", in which "multiple statements can be generating numbers at the same time".
- `wait_timeout`: "The number of seconds the server waits for activity on a noninteractive connection before closing it", and it can be set per connection. *(From a summary of the MySQL page, not a word-for-word read; the stuck-record test below confirms it.)*
- SNS Publish: "Subjects must be UTF-8 text with no line breaks or control characters, and less than 100 characters long", so an Arabic subject line is allowed.

### Phase 2 verification (2026-12-08)
- **Verified live (`deploy/notifier.py` on `Procfile`, deployed in `v2` and `v3.1`):** Placing a new order delivered **exactly one** email to `dar-al-oud-orders` within **60 seconds**, with zero duplicates across 2 running servers (`notified_orders` PK) and zero past-order spam (orders `1–60` pre-seeded before granting `notifier` DB privileges).
- Optional production soak test: stuck-record test in two Session Manager `mysql` sessions confirming `wait_timeout = 120` lock release after ~2 minutes.

## 29. "Store down" when the servers look healthy (database down, bad update, Region down): one CloudFront error-rate alarm (chosen, 2026-12-03)

**The gap:** `/health` never touches the database (§20), so if only the database fails, the servers stay "healthy" and the "healthy servers = 0" alarm (§24) stays quiet. Every page then fails: the store answers **503 "We'll be right back"** when the database is unreachable (`app.py`, error handler for `OperationalError`).

**Decision:** Abu Khalid's "store down" email for these cases comes from **one alarm on CloudFront's `5xxErrorRate`** (the §27.4 alarm, now fully defined):

| Setting | Value |
|---|---|
| Metric | CloudFront `5xxErrorRate`, statistic Average (AWS: "the percentage of all viewer requests for which the response's HTTP status code is 5xx"; CloudFront metrics "don't incur any additional cost") |
| Where | US East (N. Virginia), where CloudFront metrics are sent, so it also works when the UAE Region is down |
| Fires when | **≥ 75% in 2 consecutive 5-minute periods** |
| Missing data | **notBreaching** (no visitors = no data = nobody affected) |
| Email | SNS to **Khalid and Abu Khalid**: "STORE DOWN: most customers get an error page". The description tells Abu Khalid to call Khalid, or the trusted person Khalid named (§24 hand-over item). |
| Cost | $0.10/month for the alarm |

Unchanged: Khalid's own alerts tell him the **cause** sooner: database failover and shutdown events (RDS-EVENT-0013/0015/0049, 0004), the in-Region 5xx alarm, and "healthy servers = 0" (§24).

### Why: business reasons
1. **It measures what costs money: customers who can't buy.** One alarm covers every way the whole store can fail while the servers look fine: database down, a bad update on every server, the UAE Region down.
2. **Abu Khalid is not emailed about things that fix themselves.** A Multi-AZ failover gives errors for about 1–2 minutes, plus a few minutes of address change (AWS, RDS-EVENT-0015: "DNS propagation may take a few minutes"). To fire, errors must stay at ≥ 75% for two whole 5-minute periods: an outage shorter than about 7 minutes can never do that. False alarms would teach the owner to ignore the email (§24).
3. **A real outage reaches him within about 15 minutes.** At the peak rate (≈ SAR 375/hour) that's under SAR 100, and Khalid is already alerted earlier with the cause.
4. **75%, not 50%:** a store-wide failure makes nearly every page fail. One broken server out of two makes about half fail; that is Khalid's problem (in-Region 5xx alarm, §20), not an owner emergency.

### Rejected
| Option | Why not |
|---|---|
| Load balancer 5xx count alarm to both | A count, not a share: one threshold can't fit a quiet night and a Ramadan peak. It repeats this alarm and fails with the Region. |
| Database events also to Abu Khalid | A failover fixes itself in 1–2 minutes, so he'd be emailed about things already fixed. Misses "database up but unreachable" (wrong password or rule). |
| Health check that tests the database | Rejected in §20: it turns a 2-minute failover into a longer outage. |
| Shorter window (e.g. one 5-minute period) | A failover plus the address change could reach 75% in one period: a false emergency for the owner. |

### Build-day check (optional, if time allows)
Remove the app servers' database rule for about 15 minutes outside the demo: the email should arrive; put the rule back.

## 30. GenAI bonus: a weekly AI sales adviser email (chosen 2026-12-04)

**Decision (feature chosen by the team; design, model and prompt by Claude, to review):** every Saturday at 08:00 Riyadh time, Abu Khalid and Khalid receive one email in Arabic with **at most 5 actions** drawn from the week's sales: restock before stock or a season runs out, make a gift pack from products bought together (and add a slow seller to it), put a time-limited discount on a slow seller, watch an unusual change, and follow up on last week's advice. A third process on the app servers (`adviser: python adviser.py`, like the order notifier in §28) builds a summary of sales totals with SQL, sends it with a system prompt to **Claude Opus 5.5 on Amazon Bedrock** (global cross-Region inference profile `global.anthropic.claude-opus-5-5`, called from me-central-1), checks the JSON answer, and publishes the email through SNS. **It only suggests:** it never changes prices, stock or products. Full design: `docs/genai-adviser.md`; prompt `genai/adviser-system-prompt.md`; answer schema `genai/adviser-output-schema.json`; sample input from the starter data `genai/sample-input-2026-10-17.json`.

### Facts that shaped it
- Brief, Phase 1 slide 5: "an idea for using Amazon Bedrock to help the shop, such as product descriptions in customers' own languages. Say which model you would use, why, and what the customer experiences." Phase 2 stretch #5 is worded for product descriptions specifically.
- Starter data (`genai/build_sample_input.py`, as of 17 Oct 2026): 39 of 60 orders hold more than one product; BKH-003 (Bakhoor Rose) and BKH-004 (electric burner) were bought together in 2 orders over 26 weeks, lift 10.5; ACC-001 (Misbaha) sold none in 12 weeks with 120 in stock; OUD-004 (Royal Oud Blend) made 5 of its 7 sales in Ramadan 2026 and has 12 left.
- Bedrock model card (verified 4 Dec 2026): Opus 5.5 launched 22 Sep 2026; in me-central-1 available through Global inference only; structured outputs supported on bedrock-runtime. Bedrock data protection page: model providers have no access to customer prompts and completions.
- EventBridge is not on the menu (§28), and a Lambda inside the VPC has no route to Bedrock or Parameter Store without NAT or endpoints (§16, §28).

### Why: business reasons
1. **Value every week, not only during failures:** what to reorder before Ramadan, what to bundle, what sits unsold. The owner gets it in a few minutes on his phone, with the numbers behind each point.
2. **$0 of extra infrastructure, about SAR 25 a year** of model use (estimate: about 7,000 input and 5,000 output tokens a week at Anthropic's list price; Bedrock's price not checked).
3. **Safe by design:** the adviser's database user reads orders through a view without names, emails or addresses, may write only its own table, and cannot change the store. Nothing personal leaves the database, which makes global routing acceptable.
4. **No change to the store's code:** a separate process with its own database user, restarted by Beanstalk if it stops.

### Model: why Claude Opus 5.5
- The task is judgment over numbers (stock vs lead time and seasons, packs, when a discount helps) written in clear Arabic: strongest reasoning wins, and once a week makes it cheap.
- Rejected for now: Sonnet 5.5 (saves about SAR 12 a year; the fallback if Opus is unavailable in the sandbox Region), Haiku 5.5 (cheapest, weaker on multi-step reasoning), Amazon Nova Pro (in-Region in the UAE; plan B if sales totals must stay in the UAE), Fable 5.2 (about twice Opus's price for no needed gain).

### Rejected
| Option | Why not |
|---|---|
| A Lambda on a weekly timer | Needs EventBridge, which is blocked |
| A Lambda inside the VPC | No route to Bedrock or Parameter Store without NAT or VPC endpoints (about $8.83 a month each per zone, §28) |
| Let the AI change prices or stock itself | A wrong suggestion would change the live store with nobody checking; the owner decides |
| Send raw orders with customer names and emails | Not needed for the advice; the view hides them from the adviser entirely |
| A daily email | Too frequent for a shop with a few orders a week; weekly matches how often stock is reordered |
| Product descriptions as the only GenAI feature | Still a good idea (kept as a next step); the team chose the adviser for its weekly business value |

### Phase 2 live adaptation & verification (`v3.1`, 2026-12-08)
- **Sandbox model adaptation (documented Plan B):** Production UAE design keeps **Claude Opus 5.5** (with **Amazon Nova Pro** as in-Region Plan B in `me-central-1`). In the hackathon sandbox (`us-east-1`), Anthropic Opus 5.5 returned `AccessDeniedException` and Opus 4.6 returned `ResourceNotFoundException` (Anthropic use-case form not submitted for the sandbox account). We switched cleanly to **`us.amazon.nova-pro-v1:0`** (first-party AWS model, zero Marketplace form, routes strictly inside 3 US Regions: `us-east-1`, `us-east-2`, `us-west-2` — tighter IAM with zero `*` Region wildcards and cleaner data-residency scope than `global.*`).
- **JSON schema enforcement:** Because Nova Pro does not support Converse `outputConfig` JSON schema (`ValidationException`), `deploy/adviser.py` enforces the exact JSON schema via prompt + markdown-fence extraction + strict Python validator and retry (`docs/genai-adviser.md §5` fallback). This also ensures 100% of generated assistant text is evaluated by Bedrock Guardrails (`dar-al-oud-guardrail`, `v3`).
- **Live output verified:** Ran `adviser.py` on starter data (`2026-10-10` to `2026-10-16`) via Nova Pro + Guardrail `v3` + `adviser_orders` PII-free view; generated a real Arabic weekly sales email and delivered it to `dar-al-oud-adviser` SNS topic (5 grounded actions including `10.5×`/`9.3×` bundle pairs, two `15%` time-limited discounts with margin check reminder, and Mabroom dates trend; zero PII leaks).
- **Remaining operational note:** Season dates in the adviser's calendar are projections; update yearly. Stretch #5 is now directly satisfied by §31 (`translate_products.py`).

---

## 31. Second GenAI feature + Responsible AI: 7-language product descriptions and Bedrock Guardrails (chosen 2026-12-08)

**Decision (following Phase 1 jury feedback):** Add **7-language product descriptions** (`ar`, `id`, `ms`, `tr`, `ur`, `bn`, `fr` — the 7 languages built into `app.py`'s `LANG_NAMES`) as a second Bedrock feature in Phase 2, implemented as an **on-demand CLI tool (`translate_products.py`)** run on an app server through Session Manager (`--preview` for human review, then `--apply` writing into `product_descriptions(product_id, lang, description)`). Protect **both** customer-facing product descriptions and the weekly sales adviser (§30) with **Amazon Bedrock Guardrails** (managed content filters, prompt-attack protection, custom denied topics for medical/religious/fake-urgency/auto-change claims, profanity filter, and PII filters).

### Facts that shaped it
- Starter store (`app.py:52-53`, `templates/product.html:10-18`, `store.sql:23-29`): `LANG_NAMES` already supports `en` (base in `products.description`) plus 7 translation languages (`ar, id, ms, tr, ur, bn, fr`) with `dir="auto"` for RTL Arabic and Urdu. Once `product_descriptions` has rows, the language switcher appears with **zero store code changes**. If a translation is missing, `product.html` falls back to English.
- Brief Stretch Goal #5: *"a separate small tool, for example a Lambda function, that uses Amazon Bedrock to write product descriptions in customers' languages and saves them to the database, without changing the store's code."*
- Jury feedback: asked to bring a second Bedrock feature into Phase 1/2, apply managed Bedrock Guardrails to customer-facing text and adviser output, evaluate Knowledge Base if content grows, and document Saudi PDPL compliance for the sales/order data.
- Sandbox measurement (`free -m`, 2026-12-08): `t3.micro` (`916 MiB` total RAM) already uses `394 MiB` with OS + Beanstalk + 5 Gunicorn workers (`373 MiB` available) before adding `notifier.py` and `adviser.py`.
- Bedrock Guardrails docs (checked 2026-12-08): Standard tier covers Arabic and French (optimized) and Indonesian, Malay, Turkish, Urdu, Bengali (supported) for content filters and prompt attacks, and works with the Converse API alongside structured JSON outputs.

### Options considered for running the translation tool

| Option | How it works | Why chosen / rejected |
|---|---|---|
| **A. On-demand script via Session Manager (chosen)** | Khalid runs `translate_products.py --preview` on an app server via Session Manager, reviews output with Abu Khalid, then runs `--apply` to upsert missing `(product_id, lang)` rows using a dedicated `translator` DB user. | **Human-in-the-loop** before customer-facing text goes live; **0 MB permanent RAM** on `t3.micro`; **\$0 extra infra** (reuses VPC→RDS and IGW→Bedrock); zero risk of polling loops burning tokens; matches Stretch #5 (*"a separate small tool"*). Accepted trade-off: Khalid runs 1 command when adding new products (until then, the store falls back safely to English). |
| B. Always-on `Procfile` polling worker | A 4th persistent process on every app server polls `products` periodically and fills missing `(product_id, lang)` rows automatically. | Rejected: auto-publishes customer-facing translations without human review; consumes ~35–45 MB permanent RAM on every `t3.micro` to poll an empty queue 99.9% of the year; requires multi-server claim locking and retry-cap logic to prevent duplicate/runaway Bedrock calls. |
| C. Lambda triggered on S3 photo upload | S3 `ObjectCreated` on `images/` invokes a VPC Lambda to translate the matching product. | Rejected: (1) a Lambda inside the VPC needs paid Bedrock VPC endpoints (~\$8.83/month/AZ) or a NAT gateway (contradicts §16); (2) race condition if the photo uploads before the `products` SQL row is inserted; (3) photo replacements should only invalidate CloudFront (§22), not trigger text translation. |

### Why Bedrock Guardrails + Saudi PDPL compliance (Responsible AI)
1. **Defense in depth (`Guardrails` + deterministic Python checks):** Prompt rules are soft instructions. Managed Bedrock Guardrails enforce policy at the AWS API boundary, while Python scripts independently verify SKUs, the 20% discount cap, and exact JSON schema validity (via prompt + markdown-fence extraction + strict validator & retry on Nova Pro, ensuring 100% of assistant text passes through the guardrail).
2. **Empirical Guardrail tuning (`dar-al-oud-guardrail`, ID `jn74ox9yyf20`, `v1 → v3`, verified 2026-12-08):**
   - Started at `v1` on Standard Tier (`us.guardrail.v1:0`, covering all 7 target languages) with 3 custom denied topics (`MedicalHealthClaims`, `ReligiousRewardClaims`, `FakeUrgencyOrAutoChanges`), Harmful Content filters, Prompt Attack (High), Profanity filter, and PII (`Email`, `Phone`, `Name`, `Address`).
   - Testing across all 30 real products caught two genuine Arabic false positives:
     1. `OUD-002` (`دهن عود هندي`) triggered PII `Name` masking (`ANONYMIZED`).
     2. `PRF-001` (`مسك الطهارة` / `Musk Al-Tahara 10ml`) triggered `ReligiousRewardClaims` because semantic matching overlapped Islamic ritual-purity/pilgrim terms with religious claims.
   - Tuned to **Version `3`**: removed PII `Name` (customer names are already isolated at the MySQL `adviser_orders` view layer, and `products` is public catalog) and removed `ReligiousRewardClaims` from Bedrock Denied Topics (kept in system prompt + Option A human-in-the-loop `--preview` review). Guardrail `v3` retains Harmful Content filters, Prompt Attack (High), Profanity filter, `MedicalHealthClaims` + `FakeUrgencyOrAutoChanges` denied topics, and PII (`Email`, `Phone`, `Address`). Verified `GUARDRAIL_INTERVENED` on medical claims, fake urgency, and customer PII (`v3`).
3. **Why no Bedrock Knowledge Base (yet):** The catalog has 30 products with ~12 KB total JSON (`adviser`) and short descriptions (`translator`), which fit directly in prompt context. A Knowledge Base adds an OpenSearch Serverless vector store (costing far above a small shop's budget and blocked in the sandbox menu); it becomes the natural next step only if Dar Al-Oud grows to hundreds of SKUs, supplier PDFs, or policy/FAQ chat.
4. **Saudi PDPL compliance (Article 29 & SDAIA Cross-Border Transfer Regulation):**
   - Under **Saudi PDPL Article 29** and SDAIA's *Regulation on Personal Data Transfer Outside the Kingdom*, cross-border transfers require: (1) no prejudice to national security/vital interests, (2) a permitted purpose (e.g., fulfilling a customer contract), (3) **data minimization**, and (4) an approved legal mechanism — either an **SDAIA Adequacy Decision** or **Appropriate Safeguards** (specifically **unmodified SDAIA Standard Contractual Clauses (SCCs)**, e.g. Controller-to-Processor C2P, Binding Common Rules, or SDAIA accreditation) **plus a documented Transfer Risk Assessment (TRA)** for continuous safeguard-based transfers.
   - **AI layer (zero PII transferred):** `adviser.py` queries only the `adviser_orders` SQL view (`id, country, total_sar, status, created_at`; MySQL denies `customer_name` and `email`); `translate_products.py` reads only public catalog rows; Bedrock Guardrail `v3` blocks `Email`/`Phone`/`Address`; AWS Bedrock guarantees prompts and completions are not stored or used for training.
   - **Transactional & DR layer (`orders`, `notifier.py`, Frankfurt DR backups):** Because UAE production hosting (`me-central-1`, or sandbox `us-east-1`) and Frankfurt (`eu-central-1`) DR backups cross Saudi borders, production go-live requires executing **unmodified SDAIA C2P SCCs** via the AWS Data Processing Addendum (DPA), completing a brief **Transfer Risk Assessment (TRA)**, adding a concise Arabic/English checkout privacy notice, and migrating primary RDS + Bedrock to the **AWS Saudi Arabia Region** once live (§27.1).

### Live verification (`translate_products.py`, 2026-12-08)
- Generated, human-inspected (`0` placeholders), and published **210 descriptions** (30 products × `ar, id, ms, tr, ur, bn, fr`) via `us.amazon.nova-pro-v1:0` + Guardrail `v3` to RDS `product_descriptions`.
- Verified all **8 languages** (`en` + 7 translated, including RTL Arabic and Urdu) live on `https://d3tpjv12mjgmtd.cloudfront.net/product/16` with **zero edits to `app.py`**.

### Security (least privilege)
- **Database privileges:** `translate_products.py` accesses only `products` (`SELECT`) and `product_descriptions` (`SELECT, INSERT, UPDATE`), never `orders` or customer PII.
- **IAM (`dar-al-oud-eb-ec2-role`):** Scoped `bedrock:InvokeModel` strictly to `us.amazon.nova-pro-v1:0` across its 3 US Regions (`us-east-1`, `us-east-2`, `us-west-2`, zero `*` Region wildcards) and `bedrock:ApplyGuardrail` strictly to `dar-al-oud-guardrail` (`jn74ox9yyf20`) and `us.guardrail.v1:0` in those 3 Regions.

---

## 32. Phase 2 live verification summary (2026-12-08, Sandbox `us-east-1`)

All core, stretch, and GenAI features were built and verified live in sandbox account `7243-2388-1138` (`us-east-1`). Sandbox limits (`us-east-1` only, `t3.micro` only, `db.t3.micro` only, OpenSearch blocked, IAM users blocked, `$50` team cap / `$40` freeze) drove the documented fallbacks; production remains UAE (`me-central-1`) + Frankfurt (`eu-central-1`) DR on `t4g.micro` / `db.t4g.micro` until the AWS Saudi Arabia Region launches.

| Area | Verified live result |
|---|---|
| Live HTTPS store | `https://d3tpjv12mjgmtd.cloudfront.net` (CloudFront `E12CBJC0IFDDSY`); direct ALB access blocked by prefix-list SG + `X-Origin-Verify` header (`403`). |
| Server memory & lockfile | `free -m` on `t3.micro` (AL2023 Python 3.12, 5 Gunicorn workers): **`394 MiB` used / `916 MiB` total** (`373 MiB` available, `0` swap). Exact 19-package lockfile in `deploy/requirements.txt`. |
| Stop-a-server failure tests | Run 1: `31 s` ALB drain (surviving server `HTTP 200`, `0.24–0.36 s`). Run 2: **`19 s` ALB drain** (`17:27:36 → 17:27:55`, 3×502 + 2 timeouts, `0` errors after) and **`76 s` (`1 min 16 s`)** full Auto Scaling EC2 replacement (`ip-10-0-23-165` live at `17:28:52`); cart survived, **0 lost orders**. |
| Auto Scaling load test | `deploy/load_test.py` pushed CPU > 40% for 5 min → scaled automatically **`2 → 3 → 2`** instances. |
| Page speed (PageSpeed Insights) | **Desktop `100/100`** (`LCP 0.3 s`, FCP `0.2 s`); **Mobile throttled 4G `100/100`** (`LCP 1.3 s`, FCP `0.9 s`); Best Practices `100/100` (well under `< 2.5 s` target). |
| Photo-refresh Lambda | `dar-al-oud-cloudfront-invalidate` triggered on S3 `images/` upload → CloudFront invalidation created in **~5 s**; `dar-al-oud-photo-lambda-errors` alarm active. |
| Order Notifier (`v2`/`v3.1`) | `deploy/notifier.py` emailed `dar-al-oud-orders` within **60 s**, zero duplicates (`notified_orders` PK), zero past-order spam (orders `1–60` pre-seeded). |
| Weekly AI Sales Adviser (`v3.1`) | `deploy/adviser.py` on `us.amazon.nova-pro-v1:0` + Guardrail `v3` + `adviser_orders` PII-free view generated real Arabic weekly email on starter data (`2026-10-10` to `2026-10-16`), 5 grounded actions (`10.5×`/`9.3×` bundles, two `15%` discounts + margin check, Mabroom trend), zero PII leaks. |
| 7-Language Descriptions | `deploy/translate_products.py` (Option A `--preview` + `--apply`) published **210 descriptions** (`30 × 7` langs, `0` placeholders); all **8 languages** verified live on `/product/16`, zero edits to `app.py`. |
| Bedrock Guardrail (`v3`) | `dar-al-oud-guardrail` (`jn74ox9yyf20`, Standard Tier `us.guardrail.v1:0`) tuned `v1 → v3` to eliminate Arabic false positives (`OUD-002`, `PRF-001`); verified `GUARDRAIL_INTERVENED` on medical claims, fake urgency, and customer PII. |
