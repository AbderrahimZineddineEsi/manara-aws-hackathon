"""On-demand 7-language product description generator (Stretch Goal #5, docs/decisions.md §31).

Runs on an app server via Session Manager (Option A — human-in-the-loop review before publishing):
    python translate_products.py --preview                 # generate & save preview JSON (no DB writes)
    python translate_products.py --apply                   # generate missing descriptions & upsert DB
    python translate_products.py --apply --from-preview /tmp/descriptions_preview.json

Target languages (matching dar-al-oud-store/app.py LANG_NAMES):
    ar (Arabic), id (Indonesian), ms (Malay), tr (Turkish), ur (Urdu), bn (Bengali), fr (French)

Safety & Responsible AI:
  - Uses Amazon Bedrock Converse API with managed Bedrock Guardrail (jn74ox9yyf20 v1) + JSON schema.
  - Zero changes to store application code (app.py already reads product_descriptions).
  - Never modifies products table; only inserts/updates product_descriptions.
"""
import argparse
import json
import os
import sys

import boto3
from botocore.config import Config
import pymysql

TARGET_LANGS = {
    "ar": "Arabic",
    "id": "Bahasa Indonesia",
    "ms": "Bahasa Melayu",
    "tr": "Turkish",
    "ur": "Urdu",
    "bn": "Bengali",
    "fr": "French",
}

DB_HOST = os.environ.get("DB_HOST", "dar-al-oud-db.ce1iusmoqgxh.us-east-1.rds.amazonaws.com")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_NAME", "store")
DB_USER = os.environ.get("TRANSLATOR_DB_USER") or os.environ.get("DB_USER", "store")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-pro-v1:0")
GUARDRAIL_ID = os.environ.get("BEDROCK_GUARDRAIL_ID", "jn74ox9yyf20")
GUARDRAIL_VERSION = os.environ.get("BEDROCK_GUARDRAIL_VERSION", "3")

_ssm_client = boto3.client("ssm", region_name=AWS_REGION)
DB_PASSWORD = (
    os.environ.get("TRANSLATOR_DB_PASSWORD")
    or os.environ.get("DB_PASSWORD")
    or _ssm_client.get_parameter(Name="/dar-al-oud/db-password", WithDecryption=True)["Parameter"]["Value"]
)

SCHEMA_STR = json.dumps(
    {
        "type": "object",
        "additionalProperties": False,
        "required": list(TARGET_LANGS.keys()),
        "properties": {code: {"type": "string"} for code in TARGET_LANGS},
    }
)

SYSTEM_PROMPT = (
    "You are a careful product copywriter for Dar Al-Oud, a traditional family shop near "
    "Al-Masjid an-Nabawi in Madinah selling oud oils, bakhoor incense, perfumes, dates, "
    "gift sets, and prayer accessories to international pilgrims.\n"
    "Given one product's English name, Arabic name, category, and English description, write "
    "natural, warm, accurate product descriptions in all 7 target languages: "
    "ar (Arabic), id (Bahasa Indonesia), ms (Bahasa Melayu), tr (Turkish), ur (Urdu), "
    "bn (Bengali), fr (French).\n"
    "Strict rules:\n"
    "- Translate/adapt faithfully from the given facts only (volume, weight, origin, count, scent). "
    "Never invent ingredients, prices, discounts, or origins not stated.\n"
    "- Never make medical/health cure claims or religious reward/barakah promises.\n"
    "- Keep each description concise (1 to 3 clear sentences, natural for shoppers in that language).\n"
    "- Reply with ONLY one valid raw JSON object having exact keys "
    '"ar", "id", "ms", "tr", "ur", "bn", "fr" (all string values). No markdown code fences, '
    "no extra keys, and no commentary before or after the JSON."
)

bedrock_rt = boto3.client(
    "bedrock-runtime",
    region_name=AWS_REGION,
    config=Config(connect_timeout=10, read_timeout=60, retries={"max_attempts": 2}),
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
        autocommit=False,
    )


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


def translate_one(product: dict) -> dict:
    user_msg = (
        f"Product SKU: {product['sku']}\n"
        f"Category: {product['category']}\n"
        f"Name (EN): {product['name']}\n"
        f"Name (AR): {product['name_ar']}\n"
        f"Description (EN): {product['description']}\n"
        'Return ONLY a raw JSON object with exact keys "ar", "id", "ms", "tr", "ur", "bn", "fr".'
    )
    kwargs = {
        "modelId": MODEL_ID,
        "system": [{"text": SYSTEM_PROMPT}],
        "messages": [{"role": "user", "content": [{"text": user_msg}]}],
        "inferenceConfig": {"maxTokens": 1500, "temperature": 0.2},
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
                        "name": "product_translations",
                        "schema": SCHEMA_STR,
                    }
                },
            }
        }

    last_err = None
    for attempt in (1, 2):
        try:
            resp = bedrock_rt.converse(**kwargs)
            stop_reason = resp.get("stopReason")
            text = "".join(
                b["text"] for b in resp["output"]["message"]["content"] if "text" in b
            ).strip()
            if stop_reason == "guardrail_intervened":
                raise ValueError(
                    f"Guardrail intervened on {product['sku']} ({product['name']}): {text[:200]}"
                )
            data = extract_json_object(text)
            for code in TARGET_LANGS:
                if not isinstance(data.get(code), str) or not data[code].strip():
                    raise ValueError(f"Empty translation for {product['sku']} [{code}]")
            return data
        except Exception as exc:
            last_err = exc
            if attempt == 1:
                print(f"    Retry {product['sku']} after error: {exc}", file=sys.stderr)
    raise RuntimeError(f"Failed translating {product['sku']} after 2 attempts: {last_err}")


def apply_translations(conn, rows: list):
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO product_descriptions (product_id, lang, description)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE description = VALUES(description)
            """,
            rows,
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true", help="Generate and save preview JSON without writing to DB")
    mode.add_argument("--apply", action="store_true", help="Write descriptions to product_descriptions")
    parser.add_argument("--from-preview", help="Apply already-reviewed JSON file instead of re-calling Bedrock")
    parser.add_argument("--out", default="/tmp/descriptions_preview.json", help="Preview JSON output path")
    parser.add_argument("--product-id", type=int, help="Translate only a single product_id")
    parser.add_argument("--all", action="store_true", help="Re-translate even products that already have all 7 languages")
    args = parser.parse_args()

    conn = connect_db()
    try:
        if args.apply and args.from_preview:
            with open(args.from_preview, encoding="utf-8") as f:
                items = json.load(f)
            db_rows = [
                (item["product_id"], lang, text)
                for item in items
                for lang, text in item["translations"].items()
                if lang in TARGET_LANGS
            ]
            apply_translations(conn, db_rows)
            print(f"Applied {len(db_rows)} descriptions from {args.from_preview}.")
            return

        with conn.cursor() as cur:
            if args.product_id:
                cur.execute("SELECT * FROM products WHERE id = %s", (args.product_id,))
            else:
                cur.execute("SELECT * FROM products ORDER BY id")
            products = cur.fetchall()

            cur.execute("SELECT product_id, lang FROM product_descriptions")
            existing = {(r["product_id"], r["lang"]) for r in cur.fetchall()}

        todo = []
        for p in products:
            missing = [c for c in TARGET_LANGS if (p["id"], c) not in existing]
            if args.all or missing:
                todo.append((p, list(TARGET_LANGS.keys()) if args.all else missing))

        if not todo:
            print("All products already have all 7 language descriptions.")
            return

        print(f"Translating {len(todo)} product(s) into 7 languages via {MODEL_ID} (guardrail={GUARDRAIL_ID} v{GUARDRAIL_VERSION})...")
        preview_items = []
        db_rows = []
        for idx, (p, langs_needed) in enumerate(todo, start=1):
            trans = translate_one(p)
            selected = {c: trans[c] for c in langs_needed}
            preview_items.append({"product_id": p["id"], "sku": p["sku"], "name": p["name"], "translations": selected})
            for c, txt in selected.items():
                db_rows.append((p["id"], c, txt))
            print(f"  [{idx}/{len(todo)}] {p['sku']} {p['name']} -> {', '.join(langs_needed)}")

        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(preview_items, f, ensure_ascii=False, indent=2)
        print(f"Saved preview ({len(db_rows)} descriptions) to {args.out}")

        if args.preview:
            sample = preview_items[0]
            print(f"\nSample preview for {sample['sku']} ({sample['name']}):")
            for c, txt in sample["translations"].items():
                print(f"  [{c}] {txt}")
            print(f"\nReview {args.out}, then publish with:\n  python translate_products.py --apply --from-preview {args.out}")
        else:
            apply_translations(conn, db_rows)
            print(f"Published {len(db_rows)} descriptions into product_descriptions.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
