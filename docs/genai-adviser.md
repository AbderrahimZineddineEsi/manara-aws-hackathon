# GenAI feature: the weekly AI sales adviser

Status: feature chosen by the team on 4 Dec 2026 (weekly emails with sales advice); the design below, the model and the prompt were written by Claude and are open to review (see `deliverables/report-2-new-decisions.md`). Decision summary in `docs/decisions.md` §30.

Files:
- `genai/adviser-system-prompt.md`: the model's instructions (the "big prompt").
- `genai/adviser-output-schema.json`: the shape of the model's answer.
- `genai/build_sample_input.py`: builds the weekly input from `store.sql`, offline. `genai/sample-input-2026-10-17.json` is its output for the starter data.

---

## 1. What it does

Every **Saturday at 8:00 (Madinah time)**, Abu Khalid and Khalid receive one email, in Arabic:

1. One or two sentences on how the week went (orders and revenue against the 4 weeks before).
2. **At most 5 actions**, the most valuable first. Each has the numbers behind it, what to do this week and who does it, the expected effect and a confidence level. The kinds of action:
   - **Restock**: a product will run out before it can be refilled, or a season is coming and last year's sales say the stock won't last.
   - **Pack**: two products are often bought together, so sell them as a gift pack; a slow seller that fits can join the pack.
   - **Discount**: a product with stock hasn't sold for weeks; a time-limited discount, never above the shop's limit (20% by default).
   - **Promote / watch**: a product, category or country moving far from its usual numbers.
3. A follow-up on last week's advice: did the numbers move?

The adviser **only suggests**. It never changes prices, stock or products. Abu Khalid decides; Khalid makes the change (a price or stock update in the database through Session Manager, a new pack as a new product with its photo in S3, a reorder from the supplier).

## 2. What the customer experiences

- **Abu Khalid** (the persona): a short, plain email on his phone every Saturday, with reasons he can check in numbers. He no longer has to read order lists to know what sells, what sits on the shelf and what to reorder before Ramadan.
- **The shop's customers abroad**: gift packs built from what people already buy together, fair prices on items that sit unsold, and best-sellers still in stock in the last ten nights of Ramadan.

Example, from the starter data as of Saturday 17 Oct 2026 (the slide shows the same three points):
- *Make a pack*: the electric burner (BKH-004) and Bakhoor Rose (BKH-003) were bought together in 2 orders, 10.5 times more often than chance; Bakhoor Rose has 70 in stock and no sale in 12 weeks. Low confidence: only 2 orders.
- *15% off Misbaha* (ACC-001) for 2 weeks: none sold in 12 weeks, 120 in stock, last sale 28 June.
- *Plan for Ramadan* (about 16 weeks away): Royal Oud Blend (OUD-004) sold 5 in last Ramadan and 12 are left; check the supplier's delivery time now.

This example was written by hand from `genai/sample-input-2026-10-17.json` to show the format. The real email is written by the model, from the same input.

## 3. How it works

```
Saturday 08:00 Riyadh time
  adviser process on every app server (Procfile line, like the order notifier)
    1. claims this week's row in adviser_reports        (only one server wins)
    2. builds the weekly summary with SQL                (totals only, no customer details)
    3. calls Amazon Bedrock: Claude Opus 5.5             (system prompt + summary → JSON)
    4. checks the answer                                 (known products, discount limit, ≤ 5 actions)
    5. writes the email and publishes it to SNS          (topic dar-al-oud-adviser)
    6. saves the report in adviser_reports, status sent  (history for next week's follow-up)
```

- **Where:** a third process in the Procfile, `adviser: python adviser.py`, beside `web` (the store) and `notifier` (order emails, §28). Beanstalk starts it on every server and restarts it if it stops.
- **When:** the process wakes every 10 minutes and acts only on Saturday after 08:00 Riyadh time (UTC+3, no daylight saving). RDS stores times in UTC by default, so the week's boundaries are converted to UTC before querying.
- **Only one email:** `adviser_reports.week_start` is the primary key. Each server tries `INSERT (week_start, status='running', claimed_at=NOW())`; a duplicate-key error means another server has it. A `running` row older than 30 minutes (its server died) can be taken over with `UPDATE … WHERE status='running' AND claimed_at < NOW() - INTERVAL 30 MINUTE`; whoever updates the row owns the run. The same idea as `notified_orders` in §28.

## 4. The data it receives

Built by SQL each week (the offline script reproduces it from `store.sql`):

| Field | Meaning |
|---|---|
| `as_of`, `week_start`, `week_end` | Report day and the 7 days reported |
| `totals` | Orders, units, revenue this week, and the weekly average of the 4 weeks before |
| `products[]` | For each of the 30 products: SKU, names (English, Arabic), category, price, stock, units this week, weekly average of the 4 weeks before, units in the last 12 weeks, units in last Ramadan, units in the same weeks last year (null until a year of history exists), last sale date, days of stock left at the last 4 weeks' pace |
| `pairs[]` | Product pairs bought in the same order at least twice in the last 26 weeks, with **lift** = (orders with both × all orders) ÷ (orders with A × orders with B) |
| `countries[]` | Orders per country, this week and the 4 weeks before |
| `calendar[]` | Shop seasons in the next 120 days (Ramadan, its last ten nights, Eids, Hajj), maintained yearly |
| `settings` | `max_discount_percent` (20), `restock_lead_time_days` (7), `language` (Arabic) |
| `last_week_actions[]` | Last week's advice, from `adviser_reports` |

**No customer details:** no names, emails or addresses are in the input. The adviser's database user cannot even read them: it reads orders through a view without those columns.

```sql
CREATE VIEW adviser_orders AS
  SELECT id, country, total_sar, status, created_at FROM orders;

-- units per product (one query; :params are UTC times)
SELECT p.sku, p.name, p.name_ar, p.category, p.price_sar, p.stock,
  COALESCE(SUM(CASE WHEN o.created_at >= :week_start  AND o.created_at < :as_of      THEN oi.quantity END), 0) AS units_this_week,
  COALESCE(SUM(CASE WHEN o.created_at >= :prev4_start AND o.created_at < :week_start THEN oi.quantity END), 0) / 4 AS units_prev_4w_weekly_avg,
  COALESCE(SUM(CASE WHEN o.created_at >= :as_of - INTERVAL 12 WEEK AND o.created_at < :as_of THEN oi.quantity END), 0) AS units_last_12w,
  COALESCE(SUM(CASE WHEN o.created_at >= :ramadan_start AND o.created_at < :ramadan_end THEN oi.quantity END), 0) AS units_last_ramadan,
  MAX(o.created_at) AS last_sale
FROM products p
LEFT JOIN order_items oi ON oi.product_id = p.id
LEFT JOIN adviser_orders o ON o.id = oi.order_id AND o.created_at < :as_of
GROUP BY p.id;

-- pairs bought together (lift is computed in Python from these counts)
SELECT a.product_id AS pa, b.product_id AS pb, COUNT(DISTINCT a.order_id) AS together
FROM order_items a
JOIN order_items b ON b.order_id = a.order_id AND a.product_id < b.product_id
JOIN adviser_orders o ON o.id = a.order_id
WHERE o.created_at >= :as_of - INTERVAL 26 WEEK AND o.created_at < :as_of
GROUP BY pa, pb HAVING together >= 2;
```

Size: about 12,000 characters of JSON for 30 products, roughly 4,000–5,000 tokens.

## 5. The prompt and the answer

- **System prompt** (`genai/adviser-system-prompt.md`): who the shop is and when it sells; who reads the email and what he can act on; what to look for (stock vs lead time and seasons, packs from pairs, slow sellers, unusual changes, follow-up); rules (only facts from the data, numbers behind every action, low confidence below 5 orders, at most 5 actions, discount cap with an end date and a margin reminder, respectful tone, no health or religious claims, plain language); a reference for every input field. `{language}` is filled in by the script (Arabic).
- **User message:** `<sales_data>` + the week's JSON + "Write this week's advice."
- **Answer:** JSON with Bedrock **structured outputs** (listed as supported for this model on the bedrock-runtime endpoint), so the email always has the same shape and the script can check each action. Schema: `genai/adviser-output-schema.json` (headline, up to 5 actions with kind, products, title, evidence, this week, expected effect, confidence, discount and end date, follow-up, data notes). If structured outputs are not available in the sandbox Region on build day, the prompt already asks for JSON only; the script validates it and retries once.

## 6. Checks before anything is sent

- Every product named in an action exists; otherwise the action is dropped and noted in the email.
- No discount above the limit; no discount without an end date in the future.
- At most 5 actions.
- If the JSON is invalid twice, no advice email is sent; Khalid gets a short "weekly advice failed" message on the technical alerts topic (§24).

These checks catch format errors and broken limits. They cannot prove the advice is wise, which is why it stays advice: nothing changes in the store without Abu Khalid.

## 7. The email

Plain text (SNS email), subject under 100 characters (SNS limit; Arabic is allowed, §28):

```
Subject: دار العود: نصائح الأسبوع (10–16 أكتوبر)

السلام عليكم أبو خالد،

{headline}

ما نقترحه هذا الأسبوع:
1. {title}
   لماذا: {evidence}
   هذا الأسبوع: {this_week}
   المتوقع: {expected_effect}   (الثقة: {عالية | متوسطة | منخفضة})
2. ...

متابعة نصائح الأسبوع الماضي: {follow_up}
ملاحظات على البيانات: {data_notes}

هذه اقتراحات فقط، ولا يتغير شيء في المتجر حتى تقرر.
```

## 8. Model: Claude Opus 5.5 on Amazon Bedrock

Called from the UAE Region (me-central-1) through the **global cross-Region inference profile** `global.anthropic.claude-opus-5-5`.

Verified on the Bedrock model card (4 Dec 2026): launched on Bedrock 22 Sep 2026; in me-central-1 it is available through Global inference only (not in-Region, not Geo); structured outputs are supported on bedrock-runtime.

**Why this model**
1. **The job is judgment over numbers:** comparing stock with lead times and seasons, spotting pairs worth a pack, deciding when a discount helps and when to wait, and saying so in clear Arabic. That favours the strongest reasoning model available.
2. **It runs once a week, so the best model is cheap:** about $0.13 a run, about **SAR 25 a year** (section 11). The cheaper models would save cents.
3. **Global routing is acceptable here** because the input is sales totals with no personal data. AWS states that model providers have no access to customer prompts and completions (Bedrock data protection page).

**Alternatives**

| Model | Why not (for now) |
|---|---|
| Claude Sonnet 5.5 | Half the price, but the saving is about SAR 12 a year. Kept as the fallback if Opus is unavailable in the sandbox Region. |
| Claude Haiku 5.5 | Cheapest, but this is multi-step reasoning, not a high-volume task. |
| Amazon Nova Pro | Runs **in-Region** in the UAE. Plan B if Abu Khalid wants even sales totals kept in the UAE. Its Arabic business writing is untested by us. |
| Claude Fable 5.2 | Most capable, about twice Opus's price, for no needed gain on a 30-product shop. |

Settings: default effort (medium); try `high` on build day and compare (cost stays under SAR 50 a year). Max output about 8,000 tokens including thinking.

## 9. Where it runs, and why not a Lambda

| Option | Why not |
|---|---|
| Lambda on a weekly timer | A schedule needs Amazon EventBridge, which is not on the hackathon menu ("anything else is blocked"). Same finding as §28. |
| Lambda inside the VPC, started some other way | It could read the private database, but then it has no route to Bedrock or Parameter Store without a NAT gateway or VPC interface endpoints (§28 priced one endpoint at about $8.83 a month per zone; this needs two). |
| A separate small server | About $8 a month for one email a week (§28 priced the same idea for the notifier). |
| **A process on the app servers (chosen)** | They already reach the database (§17), the internet and AWS APIs (§16), and run 24/7. $0 of extra infrastructure. A crash can't stop the store: it is a separate process, restarted by Beanstalk. |

## 10. Security

- **Database user `adviser`:** `SELECT` on `adviser_orders` (the view), `order_items` and `products`; `SELECT, INSERT, UPDATE` on `adviser_reports`. It cannot read customer names or emails, and cannot change prices, stock or orders.
- **Password:** Parameter Store SecureString `/dar-al-oud/adviser-db-password`, passed like the store's secrets (§19).
- **IAM (instance role):** `bedrock:InvokeModel` on the global inference profile and the Opus 5.5 model (global profiles also need the model's ARN in the Regions they route to; exact resource list to verify on build day); `sns:Publish` on `dar-al-oud-adviser` only; `ssm:GetParameter` on the one new parameter.
- **Bedrock model access:** first use of an Anthropic model on Bedrock may need a one-time access request in the console; check in the sandbox.

## 11. Cost

Per run, estimated: about 7,000 input tokens (prompt about 2,000 + data about 5,000) and about 5,000 output tokens (answer about 1,500 + thinking). At Anthropic's list price for Claude Opus 5.5 ($4 per million input tokens, $20 per million output tokens): 7,000 × $4/M = $0.028 and 5,000 × $20/M = $0.10, so about **$0.13 a run, $6.7 a year, about SAR 25 a year**. Bedrock bills Claude through AWS Marketplace at its own price, not verified. SNS emails: 52 a year, inside the free allowance. Servers: already running. Shown on slide 7 as an extra beside the AWS bill, not inside it.

## 12. When something fails

| Failure | What happens |
|---|---|
| Bedrock error or timeout | The run's row is released; the next check, 10 minutes later, tries again; after 3 failed tries that Saturday, Khalid gets "weekly advice failed" on the technical topic |
| Invalid answer | One retry; then the failure path above |
| The server dies mid-run | Its `running` row expires after 30 minutes and another server takes over. Rare duplicate: the email went out but the row was not marked `sent` |
| Database failover (§7) | The run fails and is retried 10 minutes later |
| Thin data (a quiet week) | The prompt asks for fewer actions and low confidence, or none |

## 13. Testing

- **Now (offline):** `python3 genai/build_sample_input.py dar-al-oud-store/store.sql 2026-10-17` reproduces the input; numbers checked by hand against `store.sql`.
- **Prompt test:** send the system prompt and the sample input to Claude Opus 5.5 and check: valid JSON; every number quoted exists in the input; nothing invented; at most 5 actions; Arabic that a native speaker finds natural. Repeat with a busy week (a Ramadan week) and an empty week.
- **Build day:** run once by hand (`python adviser.py --now`): one email arrives with 2 servers running; a second run the same week sends nothing.

## 14. Build steps (Phase 2, after the must-haves)

1. Enable Bedrock access to Claude Opus 5.5 (or Sonnet 5.5) in the sandbox Region; test one call from Session Manager.
2. Create `adviser_orders` (view), `adviser_reports` (table) and the `adviser` user; store its password in Parameter Store.
3. Add the IAM permissions; create the SNS topic `dar-al-oud-adviser`; Abu Khalid and Khalid confirm their subscriptions.
4. Add `adviser.py`, the prompt and the schema to the bundle; add the Procfile line; deploy.
5. Run once by hand; check the email and the `adviser_reports` row.

## 15. Open points and risks

- **Scoring:** the Phase 2 stretch goal #5 is worded for one tool: "write product descriptions in customers' languages and saves them to the database". The Phase 1 slide asks for "an idea … such as product descriptions", so the adviser fits Phase 1. For Phase 2 points, ask the organizers whether another Bedrock tool counts; product descriptions can reuse the same plumbing (Bedrock access, a process on the servers) if needed.
- **Season dates** in the calendar are projections and must be updated each year.
- **Margins are unknown** to the adviser; discounts carry a reminder and a cap. Adding purchase prices later would make discount advice much better.
- **Small numbers:** a shop with a few orders a week gives thin evidence; the prompt marks such advice as low confidence, and it improves as history grows.
