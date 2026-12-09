# Stage 1 Artifact Notes (`Dar Al-Oud on AWS.zip`)

> **Source:** `Dar Al-Oud on AWS.zip` (`index.html`, 131 KB, plus 4 thumbnail JPEGs) — exported Stage 1 interactive Claude artifact (content-identical to `showcase/index.html`, differing only by `<head>` wrapper tags).  
> **Purpose:** Capture ONLY the cost calculations, calculator URLs, regional comparison framing, and business-case details present in the Stage 1 artifact that were **not** already recorded in `pricing/` or `docs/decisions.md` (§25–§27).

---

## 1. Verified AWS Pricing Calculator Share Links (Consolidated)

| Estimate | Region(s) | Scope / Monthly Total | Share URL | Source |
|---|---|---|---|---|
| **Production UAE + Frankfurt DR + Worst Case (Primary)** | **Middle East (UAE) `me-central-1`** + Frankfurt DR | `$91.88/mo` baseline (`$92.51/mo` incl. `$0.63` DR B; `$127.49/mo` 5-server worst case; matches `pricing/My Estimate(2).csv`) | `https://calculator.aws/#/estimate?id=c08faf90976b8645a6999c510fe9a1a96d0c1f35` | **Extracted from `Dar Al-Oud on AWS.zip`** (previously missing from `pricing/`) |
| US East Full On-Demand Baseline | US East (N. Virginia) `us-east-1` | `$79.27/mo` baseline (`pricing/My Estimate.csv`) | `https://calculator.aws/#/estimate?id=f71a8a1c340651cc7f07d2739215026c38284d62` | `pricing/estimates.txt` |
| US East Compute + DB Split | US East (N. Virginia) `us-east-1` | `$41.98/mo` (EC2 `$13.54` + RDS `$28.44`) | `https://calculator.aws/#/estimate?id=02f72780b4d3d569c6ee9ecb83dbd6e133361a33` | `pricing/My Estimate(1).json` |
| US East Non-Committable Split | US East (N. Virginia) `us-east-1` | `$37.29/mo` (ALB + IPv4 + CloudFront + S3 + CloudWatch + SNS) | `https://calculator.aws/#/estimate?id=f3e110181840385c8a9b72cdcfa3a3c634f5df5a` | `pricing/My Estimate.json` |

---

## 2. Multi-Region Comparison Summary (On-Demand, Same Setup)

Same configuration priced across all tested Regions: `2 × t4g.micro` (+ `2 × 8 GB gp3`), `db.t4g.micro` Multi-AZ (+ `20 GB gp3` + `5 GB` extra backup), `1 × ALB`, `5 × Public IPv4`, CloudFront (`$1.45` viewer-priced), S3, CloudWatch, SNS. (`1 USD = 3.75 SAR`; savings use Khalid's time at `1–2 h/mo`.)

| Region | App Servers (EC2+EBS) | Database (RDS+Storage) | Load Balancer | Public IPv4 | Other (CF+S3+CW+SNS) | Monthly Total | AWS SAR/yr | Saving vs Today | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **US East (N. Virginia)** | `$13.54` | `$28.44` | `$16.45` | `$18.25` | `$2.59` | **`$79.27`** | `3,567` | `40–48%` | **Rejected** — far from customers; CloudFront alarm also lives here, so a Region outage silences it |
| **US East (Ohio)** | `$13.54` | `$28.44` | `$16.45` | `$18.25` | `$2.59` | **`$79.27`** | `3,567` | `40–48%` | **Runner-up** — cheapest with working DR (copies to N. Virginia), but far from customers |
| **Middle East (Bahrain)** | `$16.17` | `$33.84` | `$20.27` | `$18.25` | `$2.72` | **`$91.25`** | `4,106` | `34–41%` | **Rejected** — `$0.63/mo` cheaper than UAE, but RDS cross-Region automated backup replication is unsupported from Bahrain |
| **Middle East (UAE)** | `$16.44` | `$33.84` | `$20.63` | `$18.25` | `$2.72` | **`$91.88`** | **`4,135`** | **`33–41%`** *(33–40% incl. DR)* | **Chosen** — closer to KSA/Egypt/Turkey/Indonesia; RDS backups replicate to Frankfurt (`+$0.63/mo`) |
| **AWS Saudi Arabia** | `?` | `?` | `?` | `?` | `?` | `?` | `?` | `?` | **Next step** — keeps customer data in-Kingdom; scheduled Dec 2026 (not yet GA) |

**Extra regional takeaways from the artifact:**
- **UAE premium over US East:** **`+$12.61/mo`** (`~SAR 568/yr`).
- **Region-invariant costs:** `5 × Public IPv4` (`$18.25/mo`), CloudFront (`$1.45/mo`, priced by viewer edge location, `$0` under permanent free allowance), S3 (`$0.03/mo`), SNS (`$0.01/mo`). The `"Other"` column differs by only **`$0.13/mo`** (`$2.59` US East vs `$2.72` Middle East), entirely from CloudWatch (`$1.10 → $1.23`).
- **Annualized 5-server worst case (UAE):** `$127.49/mo` = **`SAR 5,737/yr`** if pinned at 5 servers all year (`$128.12/mo` = `SAR 5,765/yr` incl. Frankfurt DR B).

---

## 3. UAE Commitment Cash-Flow & "Start, Then Commit" Wait-Time Model

This full cash-flow breakdown and wait-window risk/reward model was built into the Stage 1 interactive artifact (`PLANS`, `WAITS`, `OD = $91.88`, `RUN = $49.25`) and was **not** previously tabulated in `docs/decisions.md` §27.8.

### 3.1 Fixed vs. Committable Split (UAE Baseline `$91.88/mo`)
- **Non-committable running floor (`RUN = $49.25/mo`):** paid only while the shop runs — `$41.60/mo` non-compute/DB services (ALB `$20.63`, IPv4 `$18.25`, CloudFront `$1.45`, CloudWatch `$1.23`, S3 `$0.03`, SNS `$0.01`) + `$7.65/mo` storage/backup (EBS `$1.55`, RDS gp3 `$5.58`, RDS extra backup `$0.52`).
- **Committable compute + DB base (`$42.63/mo`):** EC2 `$14.89` + RDS `$27.74`. (Artifact bar chart groups all EC2+RDS lines at `$50.28` vs `$41.60` non-discountable services.)

### 3.2 Upfront vs. Ongoing Monthly Cash Flow & Total Lock-In (UAE, excl. `$0.63/mo` DR B)

| Plan | Upfront | Ongoing Monthly ("Then monthly") | Committed Portion / mo | Effective Monthly Avg | Total Locked In (`upfront + committed × term`) | AWS SAR/yr | Saved vs On-Demand |
|---|---:|---:|---:|---:|---:|---:|---:|
| **On-Demand** (start here) | `$0` | `$91.88` | `$0` | `$91.88` | `$0` | `4,135` | — |
| **1 yr, nothing upfront** (Compute SP + RDS RI) | `$0` | **`$81.51`** | `$32.26` | `$81.51` | **`$387`** (`SAR 1,452`) | `3,668` | `SAR 467 (11%)` |
| **1 yr, database upfront** (EC2 Instance SP + RDS All Upfront) | **`$226`** (`SAR 848`) | **`$58.59`** | `$9.34` | `$77.42` | **`$338`** (`SAR 1,268`) | `3,484` | `SAR 651 (16%)` |
| **3 yrs, database upfront** (EC2 Instance SP + RDS All Upfront) | **`$479`** (`SAR 1,796`) | **`$55.67`** | `$6.42` | `$68.98` | **`$710`** (`SAR 2,663`) | `3,104` | `SAR 1,030 (25%)` |

### 3.3 Wait-Before-Committing Sensitivity (`1–12` Months On-Demand Trial, UAE)

Formulas from artifact:
- **Extra paid if shop stays open:** `k × ($91.88 − plan.avg)`
- **Saved if Abu Khalid stops at month `k` (before committing):** `$49.25 × k + locked − $91.88 × k` (negative = waited past break-even)

| Wait Window | 1 yr No-Upfront: Extra if Stays / Saved if Stops | 1 yr DB-Upfront: Extra if Stays / Saved if Stops | 3 yr DB-Upfront: Extra if Stays / Saved if Stops |
|---|---|---|---|
| **1 month** | `$10` (`SAR 39`) / saves **`$344`** (`SAR 1,292`) | `$14` (`SAR 54`) / saves **`$295`** (`SAR 1,108`) | `$23` (`SAR 86`) / saves **`$667`** (`SAR 2,503`) |
| **2 months** | `$21` (`SAR 78`) / saves **`$302`** (`SAR 1,132`) | `$29` (`SAR 108`) / saves **`$253`** (`SAR 948`) | `$46` (`SAR 172`) / saves **`$625`** (`SAR 2,343`) |
| **3 months** *(covers Ramadan 2027)* | **`$31` (`SAR 117`)** / saves **`$259` (`SAR 972`)** | **`$43` (`SAR 163`)** / saves **`$210` (`SAR 788`)** | **`$69` (`SAR 258`)** / saves **`$582` (`SAR 2,183`)** |
| **6 months** | `$62` (`SAR 233`) / saves **`$131`** (`SAR 493`) | `$87` (`SAR 325`) / saves **`$82`** (`SAR 309`) | `$137` (`SAR 515`) / saves **`$454`** (`SAR 1,704`) |
| **9 months** | `$93` (`SAR 350`) / saves `$3` (`SAR 13`) *(break-even)* | `$130` (`SAR 488`) / loses `$46` | `$206` (`SAR 773`) / saves **`$326`** (`SAR 1,224`) |
| **12 months** | `$124` (`SAR 467`) / loses `$124` | `$174` (`SAR 651`) / loses `$173` | `$275` (`SAR 1,030`) / saves **`$199`** (`SAR 745`) |

---

## 4. Extra Business-Case Framing (Out-of-Pocket Cash vs. Total Cost & USD Totals)

Useful when answering Abu Khalid or judges who ask *"how much actual cash leaves the register if Khalid's time isn't paid in cash?"*:
- **Direct out-of-pocket cash (excluding Khalid's time):**
  - Today's PC (`SAR 1,500` / `$400`) + electricity (`SAR 480` / `$128`) = **`SAR 1,980/yr` (`$528/yr`)**.
  - AWS UAE On-Demand costs **`SAR 2,155/yr` (`$575/yr`)** more in direct cash (`SAR 2,183/yr` incl. `SAR 28` Frankfurt DR) — or **`SAR 1,688/yr` (`$450/yr`)** more with a 1-year no-upfront plan (`SAR 1,716/yr` incl. DR).
  - **Counter-argument:** A single repeat of last Ramadan's 2-day outage costs **`SAR 18,000` (`$4,800`)** — over **8×** the extra annual cash outlay.
- **USD equivalents (at Khalid `2 h/mo` = `SAR 1,200` / `$320/yr`; each `1 h/mo` saved reduces total by `SAR 600` / `$160/yr`):**
  - Today: `SAR 7,980/yr` = **`$2,128/yr`** (PC `$400` + electricity `$128` + Khalid `$1,600`).
  - AWS On-Demand (UAE, excl. DR): `SAR 5,335/yr` = **`$1,423/yr`** (`$1,103` AWS + `$320` Khalid) → saves **`SAR 2,645/yr` (`$705/yr`, 33%)**; incl. `$8/yr` DR B = `SAR 5,363/yr` (`$1,430/yr`).
  - AWS 1-yr no-upfront (UAE, excl. DR): `SAR 4,868/yr` = **`$1,298/yr`** (`$978` AWS + `$320` Khalid) → saves **`SAR 3,112/yr` (`$830/yr`, 39%)**; incl. `$8/yr` DR B = `SAR 4,896/yr` (`$1,306/yr`).

---

## 5. Stage 1 Artifact vs. Phase 2 Live State (Reconciliation Notes)

Do **not** cite superseded Stage 1 placeholders from `Dar Al-Oud on AWS.zip` over `docs/decisions.md` (§27.6, §27.8, §30–§32):
1. **DR inclusion in headlines:** The Stage 1 artifact kept Frankfurt DR B (`$0.63/mo` = `SAR 28/yr`) in the footnote (`SAR 4,735–5,335`, Budgets `$104 / $128`). Phase 2 final numbers fold DR B into the headline totals (**`SAR 4,763–5,363` / `33–40%`**, Budgets **`$105 / $129`**).
2. **`t4g.nano` (`-$7.44/mo`, `-SAR 335/yr`):** Listed as *"Option after trial"* in Stage 1; **ruled out in Phase 2** (`§27.6`) after live `t3.micro` measured `394 MiB / 916 MiB` RAM (leaving unsafe OOM margin on `512 MiB` `nano`).
3. **GenAI features (Stretch #5):** Marked *"Not decided / Open"* in Stage 1; **built and verified live in Phase 2** (`adviser.py` weekly Arabic email + `210` 7-language product descriptions via `translate_products.py` + Bedrock Guardrail `v3`).
4. **Unused services quick-list (`LEFT` in artifact):** Concisely summarizes why `Lightsail`, `Lambda for the store`, `DynamoDB`, `EBS for photos`, `EFS for photos`, and `DMS` were rejected (note: the artifact also listed `Snowball`, which is not on the hackathon's allowed service menu).
