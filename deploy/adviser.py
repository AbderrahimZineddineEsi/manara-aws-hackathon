"""Dar Al-Oud weekly AI sales adviser (docs/genai-adviser.md, docs/decisions.md §30).

Runs as a third process in Elastic Beanstalk Procfile:
    adviser: python adviser.py

Schedule:
  - Wakes every 10 minutes; runs automatically every Saturday >= 08:00 Asia/Riyadh (UTC+3).
  - Supports manual runs via Session Manager:
      python adviser.py --now                  # run now for current Riyadh date (preview/send)
      python adviser.py --now --date 2026-10-17 --force  # run against starter-data week
      python adviser.py --now --dry-run        # build & call Bedrock, print email without SNS/DB sent

Security & Responsible AI:
  - Connects as least-privilege MySQL user `adviser` (reads `adviser_orders` view without PII).
  - Invokes Amazon Bedrock Converse API with managed Bedrock Guardrail + strict JSON schema.
  - Validates SKUs, <=20% discount cap, future discount end dates, and <=5 actions in Python.
  - Advisory only: never modifies products, prices, or stock.
"""
import argparse
import collections
import datetime as dt
import itertools
import json
import logging
import os
import time

import boto3
from botocore.config import Config
import pymysql

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [adviser] %(message)s")
log = logging.getLogger("dar-al-oud-adviser")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RIYADH_TZ = dt.timezone(dt.timedelta(hours=3))

DB_HOST = os.environ.get("DB_HOST", "dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_NAME", "store")
DB_USER = os.environ.get("ADVISER_DB_USER", "adviser")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-pro-v1:0")
GUARDRAIL_ID = os.environ.get("BEDROCK_GUARDRAIL_ID", "jn74ox9yyf20")
GUARDRAIL_VERSION = os.environ.get("BEDROCK_GUARDRAIL_VERSION", "3")
ADVISER_TOPIC_ARN = os.environ.get("ADVISER_TOPIC_ARN", "arn:aws:sns:us-east-1:724323881138:dar-al-oud-adviser")
OPS_TOPIC_ARN = os.environ.get("OPS_TOPIC_ARN", "arn:aws:sns:us-east-1:724323881138:dar-al-oud-ops")
POLL_SECONDS = int(os.environ.get("ADVISER_POLL_SECONDS", "600"))

_ssm_client = boto3.client("ssm", region_name=AWS_REGION)
DB_PASSWORD = os.environ.get("ADVISER_DB_PASSWORD") or _ssm_client.get_parameter(
    Name="/dar-al-oud/adviser-db-password", WithDecryption=True
)["Parameter"]["Value"]

CALENDAR = [
    {"event": "Ramadan 2026 (approximate)", "start": "2026-02-18", "end": "2026-03-19"},
    {"event": "Hajj and Eid al-Adha 2026 (approximate)", "start": "2026-05-24", "end": "2026-05-29"},
    {"event": "Ramadan 2027 (approximate)", "start": "2027-02-08", "end": "2027-03-09"},
    {"event": "Last ten nights of Ramadan 2027", "start": "2027-02-27", "end": "2027-03-09"},
    {"event": "Eid al-Fitr 2027", "start": "2027-03-10", "end": "2027-03-12"},
    {"event": "Hajj and Eid al-Adha 2027 (approximate)", "start": "2027-05-14", "end": "2027-05-19"},
]
LAST_RAMADAN = ("2026-02-18", "2026-03-19")
SETTINGS = {"max_discount_percent": 20, "restock_lead_time_days": 7, "language": "Arabic"}

CONFIDENCE_AR = {"high": "عالية", "medium": "متوسطة", "low": "منخفضة"}

bedrock_rt = boto3.client(
    "bedrock-runtime",
    region_name=AWS_REGION,
    config=Config(connect_timeout=10, read_timeout=90, retries={"max_attempts": 2}),
)
sns = boto3.client(
    "sns",
    region_name=AWS_REGION,
    config=Config(connect_timeout=5, read_timeout=10, retries={"max_attempts": 2}),
)


def connect_db():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
        read_timeout=20,
        write_timeout=20,
        autocommit=False,
    )


def riyadh_day_utc_bounds(day: dt.date):
    start_riyadh = dt.datetime.combine(day, dt.time.min, tzinfo=RIYADH_TZ)
    return start_riyadh.astimezone(dt.timezone.utc).replace(tzinfo=None)


def load_prompt_and_schema():
    with open(os.path.join(BASE_DIR, "adviser-system-prompt.md"), encoding="utf-8") as f:
        prompt = f.read().replace("{language}", SETTINGS["language"])
    with open(os.path.join(BASE_DIR, "adviser-output-schema.json"), encoding="utf-8") as f:
        schema_str = json.dumps(json.load(f), ensure_ascii=False)
    prompt += (
        "\n\nImportant formatting rules:\n"
        "- Inside JSON string fields, do NOT write personal names such as 'أبو خالد' or 'خالد'; "
        "refer to the shop owner as 'المالك' and the technical maintainer as 'المسؤول التقني' "
        "(the email wrapper already greets Abu Khalid directly).\n"
        "- Reply with ONLY one valid raw JSON object matching this exact JSON Schema (no markdown "
        "code fences, no text before or after the JSON):\n"
        + schema_str
    )
    return prompt, schema_str


def build_weekly_payload(conn, as_of: dt.date):
    """Build aggregated sales summary using only the PII-free adviser_orders view."""
    week_end = as_of - dt.timedelta(days=1)
    week_start = as_of - dt.timedelta(days=7)
    prev4_start = week_start - dt.timedelta(weeks=4)
    prev4_end = week_start - dt.timedelta(days=1)
    last28_start = as_of - dt.timedelta(days=28)
    last12w_start = as_of - dt.timedelta(weeks=12)
    pairs_start = as_of - dt.timedelta(weeks=26)
    ly_start = as_of - dt.timedelta(days=365)
    ly_end = ly_start + dt.timedelta(weeks=4)
    ram_start, ram_end = (dt.date.fromisoformat(d) for d in LAST_RAMADAN)

    as_of_utc = riyadh_day_utc_bounds(as_of)

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, sku, name, name_ar, category, price_sar, stock FROM products ORDER BY id"
        )
        prod_rows = cur.fetchall()
        products = {r["id"]: r for r in prod_rows}

        cur.execute(
            "SELECT id, country, total_sar, created_at FROM adviser_orders WHERE created_at < %s",
            (as_of_utc,),
        )
        orders = {}
        for r in cur.fetchall():
            at_riyadh = r["created_at"].replace(tzinfo=dt.timezone.utc).astimezone(RIYADH_TZ).date()
            orders[r["id"]] = {
                "country": r["country"],
                "total_sar": float(r["total_sar"]),
                "day": at_riyadh,
            }

        cur.execute(
            """
            SELECT oi.order_id, oi.product_id, oi.quantity
            FROM order_items oi
            JOIN adviser_orders o ON o.id = oi.order_id
            WHERE o.created_at < %s
            """,
            (as_of_utc,),
        )
        items = [(r["order_id"], r["product_id"], int(r["quantity"])) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT report_json FROM adviser_reports
            WHERE week_start < %s AND status = 'sent'
            ORDER BY week_start DESC LIMIT 1
            """,
            (week_start,),
        )
        prev_row = cur.fetchone()
        last_week_actions = []
        if prev_row and prev_row["report_json"]:
            prev_data = (
                json.loads(prev_row["report_json"])
                if isinstance(prev_row["report_json"], str)
                else prev_row["report_json"]
            )
            last_week_actions = prev_data.get("actions", [])

    def in_range(oid, start, end):
        return start <= orders[oid]["day"] <= end

    def units(pid, start, end):
        return sum(q for o, p, q in items if p == pid and in_range(o, start, end))

    def totals(start, end, weeks=1):
        ids = [o for o in orders if in_range(o, start, end)]
        return {
            "orders": round(len(ids) / weeks, 2),
            "units": round(sum(q for o, _, q in items if o in ids) / weeks, 2),
            "revenue_sar": round(sum(orders[o]["total_sar"] for o in ids) / weeks, 2),
        }

    min_order_day = min((v["day"] for v in orders.values()), default=as_of)
    prods = []
    for pid, p in products.items():
        last_sale = max((orders[o]["day"] for o, pp, _ in items if pp == pid), default=None)
        u28 = units(pid, last28_start, week_end)
        prods.append(
            {
                "sku": p["sku"],
                "name": p["name"],
                "name_ar": p["name_ar"],
                "category": p["category"],
                "price_sar": float(p["price_sar"]),
                "stock": int(p["stock"]),
                "units_this_week": units(pid, week_start, week_end),
                "units_prev_4w_weekly_avg": round(units(pid, prev4_start, prev4_end) / 4, 2),
                "units_last_12w": units(pid, last12w_start, week_end),
                "units_last_ramadan": units(pid, ram_start, ram_end),
                "units_same_weeks_last_year": units(pid, ly_start, ly_end) if ly_start >= min_order_day else None,
                "last_sale_date": last_sale.isoformat() if last_sale else None,
                "days_of_stock_left": round(int(p["stock"]) / (u28 / 28), 1) if u28 else None,
            }
        )

    baskets = collections.defaultdict(set)
    for o, p, _ in items:
        if in_range(o, pairs_start, week_end):
            baskets[o].add(p)
    n_baskets = len(baskets)
    prod_counts = collections.Counter(p for b in baskets.values() for p in b)
    together = collections.Counter(
        pair for b in baskets.values() for pair in itertools.combinations(sorted(b), 2)
    )
    pairs = [
        {
            "sku_a": products[a]["sku"],
            "sku_b": products[b]["sku"],
            "orders_together": k,
            "lift": round(k * n_baskets / (prod_counts[a] * prod_counts[b]), 1),
        }
        for (a, b), k in together.most_common()
        if k >= 2
    ]

    c_this = collections.Counter(orders[o]["country"] for o in orders if in_range(o, week_start, week_end))
    c_prev = collections.Counter(orders[o]["country"] for o in orders if in_range(o, prev4_start, prev4_end))
    horizon = as_of + dt.timedelta(days=120)

    payload = {
        "as_of": as_of.isoformat(),
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "totals": {
            "this_week": totals(week_start, week_end),
            "prev_4w_weekly_avg": totals(prev4_start, prev4_end, 4),
        },
        "products": prods,
        "pairs": pairs,
        "countries": [
            {"country": c, "orders_this_week": c_this[c], "orders_prev_4w": c_prev[c]}
            for c in sorted(set(c_this) | set(c_prev))
        ],
        "calendar": [
            e
            for e in CALENDAR
            if dt.date.fromisoformat(e["end"]) >= as_of and dt.date.fromisoformat(e["start"]) <= horizon
        ],
        "settings": SETTINGS,
        "last_week_actions": last_week_actions,
    }
    return payload, {p["sku"] for p in products.values()}


def extract_json_object(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


def call_bedrock(system_prompt: str, schema_str: str, payload: dict):
    user_text = (
        "<sales_data>\n"
        + json.dumps(payload, ensure_ascii=False, indent=1)
        + "\n</sales_data>\nWrite this week's advice as a single raw JSON object only."
    )
    kwargs = {
        "modelId": MODEL_ID,
        "system": [{"text": system_prompt}],
        "messages": [{"role": "user", "content": [{"text": user_text}]}],
        "inferenceConfig": {"maxTokens": 4096, "temperature": 0.2},
        "guardrailConfig": {
            "guardrailIdentifier": GUARDRAIL_ID,
            "guardrailVersion": GUARDRAIL_VERSION,
        },
    }
    if "anthropic" in MODEL_ID:
        kwargs["outputConfig"] = {
            "textFormat": {
                "type": "json_schema",
                "structure": {
                    "jsonSchema": {
                        "name": "dar_al_oud_weekly_advice",
                        "schema": schema_str,
                    }
                },
            }
        }
    resp = bedrock_rt.converse(**kwargs)
    stop_reason = resp.get("stopReason")
    text = "".join(
        blk["text"] for blk in resp["output"]["message"]["content"] if "text" in blk
    ).strip()
    if stop_reason == "guardrail_intervened":
        raise ValueError(f"Bedrock Guardrail intervened on adviser output: {text[:200]}")
    return stop_reason, text


def validate_report(raw_text: str, valid_skus: set, as_of: dt.date):
    data = extract_json_object(raw_text)
    if not isinstance(data, dict):
        raise ValueError("Model output JSON is not an object")
    for k in ("headline", "actions", "follow_up", "data_notes"):
        if k not in data:
            raise ValueError(f"Missing field: {k}")
    if not isinstance(data["headline"], str) or not data["headline"].strip():
        raise ValueError("Invalid or empty headline")
    if not isinstance(data["actions"], list):
        raise ValueError("actions must be a list")
    data["follow_up"] = "" if data["follow_up"] is None else str(data["follow_up"])
    data["data_notes"] = "" if data["data_notes"] is None else str(data["data_notes"])

    valid_kinds = {"restock", "pack", "discount", "promote", "watch", "other"}
    valid_conf = {"high", "medium", "low"}
    notes = [data["data_notes"].strip()] if data["data_notes"].strip() else []
    checked_actions = []
    for act in data["actions"][:5]:
        if not isinstance(act, dict):
            raise ValueError("Action entry must be an object")
        for req in ("kind", "skus", "title", "evidence", "this_week", "expected_effect", "confidence"):
            if req not in act:
                raise ValueError(f"Action missing required field: {req}")
        if act["kind"] not in valid_kinds:
            act["kind"] = "other"
        if act["confidence"] not in valid_conf:
            act["confidence"] = "low"
        if not isinstance(act["skus"], list):
            raise ValueError("Action skus must be a list")
        bad_skus = [s for s in act["skus"] if s not in valid_skus]
        if bad_skus:
            notes.append(f"تم استبعاد توصية تحتوي على رمز منتج غير معروف ({', '.join(bad_skus)}).")
            continue
        disc = act.get("discount_percent")
        if disc is not None:
            if not isinstance(disc, (int, float)) or disc <= 0 or disc > SETTINGS["max_discount_percent"]:
                notes.append(f"تم تعديل أو استبعاد خصم خارج الحد المسموح ({disc}%): {act.get('title','')}")
                continue
            until = act.get("until")
            if not until or dt.date.fromisoformat(str(until)) <= as_of:
                notes.append(f"تم استبعاد خصم بدون تاريخ انتهاء مستقبلي: {act.get('title','')}")
                continue
        checked_actions.append(act)

    data["actions"] = checked_actions
    data["data_notes"] = " ".join(notes).strip()
    return data


def format_email(report: dict, week_start: str, week_end: str):
    subject = f"دار العود: نصائح الأسبوع ({week_start} إلى {week_end})"
    lines = [
        "السلام عليكم أبو خالد،",
        "",
        report["headline"],
        "",
    ]
    if report["actions"]:
        lines.append("ما نقترحه هذا الأسبوع:")
        for idx, act in enumerate(report["actions"], start=1):
            conf_ar = CONFIDENCE_AR.get(act["confidence"], act["confidence"])
            lines.append(f"{idx}. {act['title']}")
            lines.append(f"   لماذا: {act['evidence']}")
            lines.append(f"   هذا الأسبوع: {act['this_week']}")
            lines.append(f"   المتوقع: {act['expected_effect']}   (الثقة: {conf_ar})")
            if act.get("discount_percent"):
                lines.append(f"   حد الخصم: {act['discount_percent']}% حتى {act['until']} (تأكد من هامش الربح)")
            lines.append("")
    else:
        lines.append("لا توجد تغييرات مطلوبة هذا الأسبوع بناءً على البيانات الحالية.")
        lines.append("")

    if report["follow_up"]:
        lines.append(f"متابعة نصائح الأسبوع الماضي: {report['follow_up']}")
    if report["data_notes"]:
        lines.append(f"ملاحظات على البيانات: {report['data_notes']}")
    lines.extend(["", "هذه اقتراحات فقط، ولا يتغير شيء في المتجر حتى تقرر."])
    return subject[:99], "\n".join(lines)


def claim_week(conn, week_start: dt.date, force: bool):
    with conn.cursor() as cur:
        if force:
            cur.execute(
                """
                INSERT INTO adviser_reports (week_start, status, claimed_at)
                VALUES (%s, 'running', NOW())
                ON DUPLICATE KEY UPDATE status='running', claimed_at=NOW()
                """,
                (week_start,),
            )
            conn.commit()
            return True
        try:
            cur.execute(
                "INSERT INTO adviser_reports (week_start, status, claimed_at) VALUES (%s, 'running', NOW())",
                (week_start,),
            )
            conn.commit()
            return True
        except pymysql.err.IntegrityError as exc:
            conn.rollback()
            if exc.args and exc.args[0] == 1062:
                cur.execute(
                    """
                    UPDATE adviser_reports
                    SET claimed_at = NOW()
                    WHERE week_start = %s AND status = 'running'
                      AND claimed_at < NOW() - INTERVAL 30 MINUTE
                    """,
                    (week_start,),
                )
                won = cur.rowcount == 1
                conn.commit()
                return won
            raise


def run_for_date(as_of: dt.date, force: bool = False, dry_run: bool = False):
    week_start = as_of - dt.timedelta(days=7)
    week_end = as_of - dt.timedelta(days=1)
    conn = connect_db()
    try:
        if not dry_run and not claim_week(conn, week_start, force):
            log.info("Week %s already claimed or sent; skipping.", week_start)
            return False

        payload, valid_skus = build_weekly_payload(conn, as_of)
        system_prompt, schema_str = load_prompt_and_schema()

        last_err = None
        report = None
        for attempt in (1, 2):
            try:
                stop_reason, raw_text = call_bedrock(system_prompt, schema_str, payload)
                log.info("Attempt %d Bedrock stopReason=%s, chars=%d", attempt, stop_reason, len(raw_text))
                report = validate_report(raw_text, valid_skus, as_of)
                break
            except Exception as exc:
                last_err = exc
                log.warning("Attempt %d failed (%s)", attempt, exc)

        if report is None:
            if not dry_run:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE adviser_reports SET status = 'failed' WHERE week_start = %s",
                        (week_start,),
                    )
                conn.commit()
                if OPS_TOPIC_ARN:
                    sns.publish(
                        TopicArn=OPS_TOPIC_ARN,
                        Subject="Dar Al-Oud OPS: Weekly AI adviser failed",
                        Message=f"Weekly AI sales adviser failed for week {week_start}: {last_err}",
                    )
            raise RuntimeError(f"Adviser failed twice: {last_err}")

        subject, body = format_email(report, week_start.isoformat(), week_end.isoformat())
        if dry_run:
            print(f"Subject: {subject}\n\n{body}")
            return True

        sns.publish(TopicArn=ADVISER_TOPIC_ARN, Subject=subject, Message=body)
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE adviser_reports
                SET status = 'sent', sent_at = NOW(), report_json = %s
                WHERE week_start = %s
                """,
                (json.dumps(report, ensure_ascii=False), week_start),
            )
        conn.commit()
        log.info("Sent weekly adviser email for %s..%s (%d actions).", week_start, week_end, len(report["actions"]))
        return True
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--now", action="store_true", help="Run immediately and exit")
    parser.add_argument("--date", help="Override Riyadh report date YYYY-MM-DD (e.g. 2026-10-17)")
    parser.add_argument("--force", action="store_true", help="Re-run even if week already sent")
    parser.add_argument("--dry-run", action="store_true", help="Print email without SNS publish or DB update")
    args = parser.parse_args()

    if args.now:
        as_of = (
            dt.date.fromisoformat(args.date)
            if args.date
            else dt.datetime.now(RIYADH_TZ).date()
        )
        run_for_date(as_of, force=args.force, dry_run=args.dry_run)
        return

    log.info("AI sales adviser daemon started (model=%s, guardrail=%s v%s)", MODEL_ID, GUARDRAIL_ID, GUARDRAIL_VERSION)
    while True:
        try:
            now_riyadh = dt.datetime.now(RIYADH_TZ)
            # Saturday is weekday() == 5, at or after 08:00 Asia/Riyadh
            if now_riyadh.weekday() == 5 and now_riyadh.hour >= 8:
                run_for_date(now_riyadh.date())
        except Exception as exc:
            log.error("Scheduled adviser cycle error: %s", exc)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
