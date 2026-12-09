# Dar Al-Oud, Always Open — 6-Minute Live Demo & Stage Script (Team SAM)

**Format:** 6-minute presentation + live demo, followed by 2 minutes of Jury Q&A (Brief p. 14).
**Tone:** Plain, direct, persuasive — speak to **Abu Khalid** first (clear business outcomes), then back every claim with exact live AWS engineering proof for the judges.
**Deck:** [Dar-Al-Oud_Always-Open_Phase2_deck.pdf](file:///home/zeno/Documents/work/Competitions/manara_hackathon/deliverables/phase-2/Dar-Al-Oud_Always-Open_Phase2_deck.pdf) (5 slides)
**Live Storefront:** <https://d3tpjv12mjgmtd.cloudfront.net>
**Official Juries GitHub Repo:** <https://github.com/AbderrahimZineddineEsi/aws-manarah-hackathon-official>
**Evidence & Fallback Playback:** [live-verification-and-scenarios.md](file:///home/zeno/Documents/work/Competitions/manara_hackathon/deliverables/phase-2/live-verification-and-scenarios.md)

---

## Pre-Stage 60-Second Setup (Open Before Walking Up)

Open **4 browser tabs** left to right (set zoom to `110%`, hide bookmarks bar):

| Tab | URL / View | Ready State |
|---|---|---|
| **Tab 1** | `Dar-Al-Oud_Always-Open_Phase2_deck.pdf` (Full screen) | Open on **Slide 1** |
| **Tab 2** | `https://d3tpjv12mjgmtd.cloudfront.net` | Storefront home page loaded cleanly (`Cart (0)`) |
| **Tab 3** | AWS Console → **EC2 → Instances** (`us-east-1`, filtered to `Running`) | Only the 2 live Elastic Beanstalk app servers visible; columns showing **Name**, **Instance ID**, **Private IPv4**, **Availability Zone**, **Instance state** |
| **Tab 4** *(fast switch)* | `https://d3tpjv12mjgmtd.cloudfront.net/product/16` | Pre-loaded Ajwa Dates 1kg page (8-language switcher ready) |

> **Pre-check 10 min before stage:** Confirm **2/2 EC2 instances are Running** and `https://d3tpjv12mjgmtd.cloudfront.net/health` returns `HTTP 200` on both private IPs (if you rehearsed a Stop-a-Server test earlier, wait ~2.5 min for Auto Scaling to restore both healthy instances). Keep Tab 2 and Tab 3 clean and uncluttered.

### If Venue Wi-Fi Lags (Fallback Rule)
- **Keep the Stop-a-Server test live** — judges want to see a real server stopped on stage. If the ALB drain takes 5 extra seconds over slow Wi-Fi, press `F5` once more and state calmly: *"That is the 19-to-22-second health-check drain finishing — one refresh and the surviving server picks up the cart."*
- Only if venue Wi-Fi drops completely for browsing or Console pages, open [live-verification-and-scenarios.md](file:///home/zeno/Documents/work/Competitions/manara_hackathon/deliverables/phase-2/live-verification-and-scenarios.md) locally to show the timestamped screenshots and terminal logs (`83/83 HTTP 200`, Order `#69`, `53,137` load-test requests, PageSpeed `100/100`, Guardrail `v3` blocks).

---

## Flexible Speaker Split (1, 2, or 4 Teammates)

- **4 Presenters:**
  - **Speaker 1 (`0:00–1:30`):** Problem (`Slide 1`) + Live Store, 8 Languages & First Order (`Tab 2` / `Tab 4`)
  - **Speaker 2 (`1:30–2:30`):** Live Stop-a-Server Failure Test (`Tab 2 → Tab 3 → Tab 2`)
  - **Speaker 3 (`2:30–4:00`):** Architecture, Auto Scaling `2 → 3 → 2`, GenAI & Guardrail `v3` (`Slides 2 & 4`)
  - **Speaker 4 (`4:00–6:00`):** Business Case for Abu Khalid (`Slide 3`) + Security, DR, PDPL & Closing (`Slide 5`)
- **2 Presenters:** Split cleanly at `2:30` (Presenter A runs live demo `0:00–2:30`; Presenter B runs architecture, AI, business case & closing `2:30–6:00`).
- **1 Presenter:** Follow the timestamps continuously; pause 2 seconds between `[CLICK]` transitions.

> **Deck navigation cue:** Brief p. 14 puts Architecture/GenAI (`2:30–4:00`) before Business Case (`4:00–5:30`), which uses Slides `1 → 2 → 4 → 3 → 5`. If you prefer zero slide-jumping (`1 → 2 → 3 → 4 → 5`), simply swap Section 4b (`Slide 4`) and Section 5 (`Slide 3`) — every Brief topic keeps its exact time budget.

---

## Minute-by-Minute Stage Script (`0:00 – 6:00`)

### 1. Problem & Owner's Worry (`0:00 – 0:30`)

- `[ON SCREEN]` **Tab 1 — Slide 1** (*Dar Al-Oud, Always Open — Live on AWS*).
- **Say:**
  > "Assalamu Alaikum. Meet Abu Khalid — a second-generation oud and dates merchant in Al-Madinah shipping gifts to pilgrims in 15 countries. Last Ramadan, a two-day power cut took his office PC offline and cost him roughly **18,000 SAR** in lost orders, while his nephew Khalid spends **10 hours every month** running manual backups on USB sticks.
  >
  > Today, Dar Al-Oud is **live on AWS** over HTTPS — scoring **100 out of 100** on Google PageSpeed, speaking **8 languages**, costing **33 to 40 percent less** every year, and running with **zero lines changed** in the store's code. Let's prove it live."

---

### 2. Live Store, 8 Languages & First Order (`0:30 – 1:30`)

- `[CLICK]` Switch to **Tab 2** (`https://d3tpjv12mjgmtd.cloudfront.net`).
- `[CLICK]` Scroll briefly across the homepage to show instant product photo loading from S3 through CloudFront (`OAC`).
- `[CLICK]` Open **Ajwa Dates 1kg** (`/product/16`, or switch to pre-loaded **Tab 4**).
- `[CLICK]` Click **العربية** → show Arabic description.
- `[CLICK]` Click **Bahasa Indonesia** → show Indonesian description live.
- `[CLICK]` Click **Add to cart** → **Cart** → **Checkout** → enter quick test order (`Judge Demo`, `demo@example.com`, `Al-Madinah`) → click **Place order**.
- `[ON SCREEN]` Point to the order confirmation and the footer line: `Served by ip-10-0-x-x.ec2.internal`.
- **Say while clicking:**
  > "Here is the live storefront over HTTPS. Product photos load from private S3 through CloudFront edge servers worldwide — verified on Google PageSpeed Insights at **100 out of 100** on Desktop with a **0.3-second LCP**, **100 out of 100** on Mobile Slow 4G with a **1.0-second LCP**, and **100 out of 100** on Best Practices — comfortably beating the **2.5-second** target.
  >
  > Opening Ajwa Dates, a buyer from Riyadh switches to **Arabic** — and a pilgrim from Jakarta switches to **Bahasa Indonesia** — part of **8 live languages** and **210 human-reviewed descriptions** added with zero changes to `app.py`.
  >
  > I will add a box to the cart and place an order... confirmed. Within a minute, our sidecar notifier emails Abu Khalid this exact order with zero duplicate alerts across servers. Notice the footer showing which server handled us: `ip-10-0-x-x`."

---

### 3. Live Stop-a-Server Failure Test (`1:30 – 2:30`)

- `[CLICK]` On **Tab 2**: Add **Cambodian Oud Oil 3ml** (`SAR 450.00`) to Cart. Open **Cart** (`Cart (1)`), leave it visible, and read the footer IP aloud (e.g., `ip-10-0-47-88`).
- `[CLICK]` Switch to **Tab 3 (AWS EC2 Console)**: Point to the **2 running EC2 servers** across two different Availability Zones.
- **Invite a judge:** *"Which of these two servers should we stop right now?"* (Even stronger if they pick the server currently serving the cart.)
- `[CLICK]` Select the judge's chosen instance → **Instance state → Stop instance → Stop**.
- **Keep speaking calmly for ~20–25 seconds while the ALB drains the stopped server:**
  > "While that server shuts down, here is what happens automatically. AWS's default load balancer waits 75 seconds before noticing a failed server — we tuned our `/health` check to **10 seconds, 2 failures**, so the ALB drains traffic to the healthy server in roughly **19 to 22 seconds**. In our verification run, the surviving server then handled **83 out of 83 consecutive HTTP 200 requests** with zero errors.
  >
  > Because our Flask session `SECRET_KEY` is shared securely through Parameter Store, the customer's cart cookie stays valid on every server. And within **76 seconds to 2.5 minutes**, Auto Scaling across 3 Availability Zones automatically launches a healthy replacement with zero manual intervention from Khalid."
- `[CLICK]` Switch back to **Tab 2** → press **Refresh (`F5`)** on the Cart page.
- `[ON SCREEN]` Point at TWO proofs:
  1. **Cambodian Oud Oil 3ml (`SAR 450.00`) is still in the cart.**
  2. **The footer now shows the OTHER surviving server IP.**
- `[CLICK]` Click **Checkout → Place order** (`Judge Failover Test`) → **Order confirmed.**
- **Say:**
  > "Refreshing now — the cart is **100 percent intact**, served by the surviving server in another zone, and the order completes while the stopped server is still down. **Zero lost orders.**"

---

### 4. Architecture, Scaling (`2 → 3 → 2`) & GenAI / Guardrail `v3` (`2:30 – 4:00`)

- `[CLICK]` Switch to **Tab 1 — Slide 2** (*Always open — through server stops, Ramadan rushes, and global traffic*) (`2:30 – 3:15`).
- **Say:**
  > "Here is the complete production architecture designed for **AWS UAE (`me-central-1`)** with a low-cost **Frankfurt disaster-recovery copy**, verified live in our sandbox.
  >
  > We designed for a **99.9 percent availability architecture target** — and rather than claiming uptime we have not run for a year, we backed that target with live proof: Multi-AZ RDS MySQL, 3-AZ Auto Scaling, global CloudFront outage alerting, and three live tests:
  > 1. **Stop-a-server test:** **19-to-22-second** ALB drain, **83 out of 83** consecutive `HTTP 200` on the surviving node, **zero lost orders**, and automatic replacement in **76 seconds to 2.5 minutes**.
  > 2. **Ramadan rush load test:** we drove **53,137 live requests** in under 5 minutes — **186 requests per second** with **zero errors**. CPU peaked at **93 percent**, Auto Scaling automatically grew from **2 to 3 servers** across all 3 Availability Zones, and scaled back from **3 to 2** once traffic stopped.
  > 3. **Worldwide speed:** **100 out of 100** on Google PageSpeed Insights."

- `[CLICK]` Advance to **Slide 4** (*Helpful AI that speaks to pilgrims — and protects your shop*) (`3:15 – 4:00`).
- **Say:**
  > "Next, two practical GenAI features on Amazon Bedrock using **Nova Pro** — with **Responsible AI** enforced at every layer:
  >
  > On the left is a **real Saturday-morning email** generated by our Weekly Arabic Sales Adviser from the starter orders: it identified two real gift bundles bought together **10.5 times** and **9.3 times** more often than chance, suggested a **15 percent** time-limited discount on slow movers with a margin reminder, and costs roughly **25 SAR a year**. Most importantly: **it only suggests — Abu Khalid decides.**
  >
  > On the right are our **210 descriptions across 8 live languages** (zero code edits) and **Bedrock Guardrail `v3`**, empirically tuned on our Arabic catalog so authentic names like *دهن عود هندي* and *مسك الطهارة* pass cleanly while **medical claims, fake urgency, and customer PII are blocked**.
  >
  > For **Saudi PDPL (Article 29)**: zero customer names or emails ever reach Bedrock — MySQL isolates the AI user to a locked `adviser_orders` view and rejects direct reads of `orders` with error `1142`. Transactional orders and Frankfurt DR use **SDAIA Standard Contractual Clauses** and a **Transfer Risk Assessment** today, with a direct roadmap to the **AWS Saudi Arabia Region** once it opens."

---

### 5. Business Case for Abu Khalid (`4:00 – 5:30`)

- `[CLICK]` Switch to **Slide 3** (*33–40% lower yearly cost — with automatic bill protection*).
- **Say:**
  > "Abu Khalid's biggest concern is not technology — it is surprise monthly bills. Here are the honest yearly numbers in Saudi Riyals, verified in our clickable **AWS UAE Pricing Calculator**.
  >
  > **Today**, running the office PC costs **7,980 SAR a year**: 1,500 SAR for hardware, 480 SAR for electricity, and **6,000 SAR** of Khalid's time at 10 hours a month — excluding the shop's internet line from both sides because the physical store still needs it.
  >
  > **On AWS UAE plus Frankfurt DR**, the full AWS bill is **4,163 SAR a year** On-Demand. Because backups, patching, and recovery are automated, Khalid's time drops to **1 to 2 hours a month** (600 to 1,200 SAR). Total all-in operating cost is **4,763 to 5,363 SAR a year** — **33 to 40 percent less** from day one, and over **70 percent below** the \$400 monthly ceiling.
  >
  > We recommend starting **On-Demand** for the first Ramadan to measure real demand, then moving to a **1-year plan** to lower the AWS bill to **3,696 SAR a year**.
  >
  > We separate **Always-On** (~`$89/month` for 2 servers and a synced Multi-AZ database) from **Scales-With-Demand** (~`$3/month` average; extra servers capped at 5 max at `$0.016/hour` each). And we show last Ramadan's **18,000 SAR** outage separately as removed risk — never inflated into yearly savings.
  >
  > Finally, **AWS Budgets** is active today well under the sandbox cap, with production alerts at **\$104** and **\$128** plus a **15-minute alarm** if a third server stays up — so Abu Khalid never gets a surprise bill."

---

### 6. Security, Backups, DR & Closing (`5:30 – 6:00`)

- `[CLICK]` Advance to **Slide 5** (*Safe by default, easy for Khalid, built to grow in Madinah*).
- **Say:**
  > "To close, four guarantees for Abu Khalid:
  > 1. **Locked database & automated backups:** Multi-AZ MySQL sits in private subnets with zero internet access, **35-day automatic point-in-time backups** (replacing USB sticks), and **zero SSH keys or open port 22** — only audited Session Manager.
  > 2. **Clean move & Frankfurt DR:** a rehearsed **15-minute off-season cutover**, plus a **4-hour RTO Frankfurt disaster-recovery copy** for \$0.63 a month.
  > 3. **Calm operations:** Abu Khalid receives order confirmations and critical outage alerts only; Khalid handles technical notices in 1 to 2 hours a month.
  > 4. **Repeatable Madinah blueprint:** aligned with **Saudi Vision 2030**, with all code, runbooks, and verification evidence published in our official GitHub repository.
  >
  > Thank you to Manara, Prince Mugrin University, our mentors, and the judges. We are ready for your questions."

---

## 2-Minute Jury Q&A Rapid-Fire Cues (`6:00 – 8:00`)

**Rule:** Answer in **15–25 seconds** — conclusion first, one verified live number, stop. Full reference: [docs/jury-qa.md](file:///home/zeno/Documents/work/Competitions/manara_hackathon/docs/jury-qa.md).

| If a Judge Asks... | 15-Second Direct Answer |
|---|---|
| **"Which 7 Rs strategy? Why not Refactor or Rehost?"** | **Replatform.** Zero code changes rules out Refactor (`0` lines changed in `app.py`); Rehost leaves OS patching, MySQL backups, and failover on Khalid. Replatform moves cleanly to Elastic Beanstalk + Multi-AZ RDS + S3 + CloudFront via environment variables. |
| **"Why not `t4g.nano` (512 MiB) to save money?"** | Live `free -m` on our server with all 3 processes (`web`, `notifier`, `adviser`) measured **`465 / 916 MiB` used** (`303 MiB` available, `0` swap). A `512 MiB` `nano` would OOM-crash under load; 1 hour of Ramadan downtime (`~375 SAR`) wipes out an entire year of `nano` savings (`~335 SAR`). |
| **"How do you prove `99.9%` uptime?"** | We explicitly state **`99.9%` is our architecture target**, not a 12-month claim — backed live by Multi-AZ RDS, 3-AZ Auto Scaling (`2 → 3 → 2`, `0` errors across `53,137` requests), `19–22 s` automatic failover (`83/83 HTTP 200`), and out-of-Region CloudFront outage alerting. |
| **"Why not Lightsail / ECS / Aurora / Secrets Manager / Route 53?"** | ECS, Aurora, Secrets Manager, Route 53, ACM, WAF, and EventBridge are blocked on the hackathon service menu — we used allowed equivalents cleanly (Elastic Beanstalk, Multi-AZ RDS, Parameter Store `SecureString`, CloudFront TLS, `Procfile` sidecars). Lightsail lacks Auto Scaling. |
| **"Why aren't app servers in private subnets behind NAT Gateways?"** | Three NAT Gateways add **`$95/month`** — more than the entire store's AWS bill. App servers hold **zero customer data** (RDS is strictly private), have **no SSH keys / port 22 closed**, and accept traffic **only** from the ALB Security Group. |
| **"How do you stop someone bypassing CloudFront to hit the ALB?"** | Two locks: the ALB Security Group accepts port `80` **only** from the AWS-managed CloudFront prefix list (`pl-3b927c52`), and the ALB listener enforces a secret `X-Origin-Verify` header (`403` default). Direct `curl` to the ALB times out live while CloudFront returns `HTTP/2 200`. |
| **"Why isn't Frankfurt DR deployed live in the sandbox?"** | Hackathon rule restricts work to the assigned sandbox Region (`us-east-1`), and sandbox IAM blocks cross-Region creation. We verified UAE → Frankfurt RDS backup replication (`$0.63/mo`, `4-hour RTO`, `24-hour cross-Region RPO` / `5-min in-Region RPO`) and enabled 35-day backups + S3 Versioning live. |
| **"How did you add 8 languages, order emails, and AI with zero code edits?"** | `app.py` already supported `product_descriptions` and `/lang/<code>` (populated by `translate_products.py`). `notifier.py` and `adviser.py` run as separate Elastic Beanstalk `Procfile` sidecars with least-privilege MySQL users. |
| **"Why Nova Pro, and what did Guardrail `v3` fix?"** | Nova Pro (`us.amazon.nova-pro-v1:0`) was our documented Plan B when Anthropic Marketplace forms were blocked in sandbox. Testing all 30 Arabic products caught two false positives (`دهن عود هندي` and `مسك الطهارة`); tuning to **`v3`** passed all **210 descriptions (`0` placeholders)** while blocking `3/3` adversarial probes (medical claims, fake urgency, PII). |
| **"How do you comply with Saudi PDPL (Article 29)?"** | **Zero PII reaches AI:** MySQL locks the `adviser` user to the de-identified `adviser_orders` view (direct `SELECT` on `orders` fails with error **`1142`**), reinforced by Guardrail `v3` and Bedrock no-training. Transactional orders and Frankfurt DR use **SDAIA SCCs + TRA**, ready to move straight to the **AWS Saudi Arabia Region** once open. |
| **"Doesn't a shallow `/health` endpoint hide a database failure?"** | Intentional design: querying RDS inside `/health` causes Auto Scaling to terminate healthy web servers during a normal 1–2 min Multi-AZ failover. We detect DB and Region failures through **3 layers**: ALB 5xx alarm (5 min), instant RDS event SNS emails, and global CloudFront 5xx alarm (10 min). |
| **"Why `mysqldump` instead of AWS DMS?"** | The entire database (`store.sql`) is **`16 KB`** — `mysqldump` migrates in seconds with zero office firewall/VPN changes, delivering the same clean 15-minute off-season cutover without DMS setup overhead. |
