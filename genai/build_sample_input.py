"""Build the AI sales adviser's weekly input from the starter data (store.sql), offline.

The production adviser computes the same fields with SQL against RDS (see docs/genai-adviser.md).
This script reproduces them from store.sql so the prompt can be tested without a database.

Usage: python3 genai/build_sample_input.py dar-al-oud-store/store.sql 2026-10-17 > genai/sample-input.json
The date is the report day (a Saturday); the week reported is the 7 days before it.
"""
import collections
import datetime as dt
import itertools
import json
import re
import sys

# Season dates are projections from news sources; check them each year (docs/genai-adviser.md).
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


def parse(path):
    s = open(path, encoding="utf-8").read()
    prod_block = re.search(r"INSERT INTO products \([^)]*\) VALUES(.*?);\n", s, re.S).group(1)
    products = {}
    for p in re.findall(r"\((\d+),\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*([\d.]+),\s*(\d+),", prod_block):
        products[int(p[0])] = {"sku": p[1], "name": p[2], "name_ar": p[3], "category": p[4],
                               "price_sar": float(p[5]), "stock": int(p[6])}
    ord_block = re.search(r"INSERT INTO orders \([^)]*\) VALUES(.*?);\n", s, re.S).group(1)
    orders = {}
    for r in re.findall(r"\((\d+),\s*'[^']*',\s*'[^']*',\s*'([^']*)',\s*([\d.]+),\s*'[^']*',\s*'([^']*)'\)", ord_block):
        # customer name and email are deliberately not read: the adviser never sees them
        orders[int(r[0])] = {"country": r[1], "total_sar": float(r[2]), "at": dt.datetime.fromisoformat(r[3])}
    item_block = re.search(r"INSERT INTO order_items \([^)]*\) VALUES(.*?);\n", s, re.S).group(1)
    items = [(int(o), int(p), int(q)) for _, o, p, q, _ in
             re.findall(r"\((\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", item_block)]
    return products, orders, items


def build(path, as_of):
    products, orders, items = parse(path)
    week_end = as_of - dt.timedelta(days=1)
    week_start = as_of - dt.timedelta(days=7)
    day = lambda o: orders[o]["at"].date()

    def in_range(o, start, end):
        return start <= day(o) <= end

    prev4_start, prev4_end = week_start - dt.timedelta(weeks=4), week_start - dt.timedelta(days=1)
    last28_start = as_of - dt.timedelta(days=28)
    last12w_start = as_of - dt.timedelta(weeks=12)
    pairs_start = as_of - dt.timedelta(weeks=26)
    ly_start, ly_end = as_of - dt.timedelta(days=365), as_of - dt.timedelta(days=365) + dt.timedelta(weeks=4)
    ram_start, ram_end = (dt.date.fromisoformat(d) for d in LAST_RAMADAN)

    def units(pid, start, end):
        return sum(q for o, p, q in items if p == pid and in_range(o, start, end))

    def totals(start, end, weeks=1):
        ids = [o for o in orders if in_range(o, start, end)]
        return {"orders": round(len(ids) / weeks, 2),
                "units": round(sum(q for o, p, q in items if o in ids) / weeks, 2),
                "revenue_sar": round(sum(orders[o]["total_sar"] for o in ids) / weeks, 2)}

    prods = []
    for pid, p in products.items():
        last = max((day(o) for o, pp, q in items if pp == pid and day(o) < as_of), default=None)
        u28 = units(pid, last28_start, week_end)
        prods.append({
            **p,
            "units_this_week": units(pid, week_start, week_end),
            "units_prev_4w_weekly_avg": round(units(pid, prev4_start, prev4_end) / 4, 2),
            "units_last_12w": units(pid, last12w_start, week_end),
            "units_last_ramadan": units(pid, ram_start, ram_end),
            "units_same_weeks_last_year": units(pid, ly_start, ly_end) if ly_start >= min(day(o) for o in orders) else None,
            "last_sale_date": last.isoformat() if last else None,
            "days_of_stock_left": round(p["stock"] / (u28 / 28), 1) if u28 else None,
        })

    baskets = collections.defaultdict(set)
    for o, p, q in items:
        if in_range(o, pairs_start, week_end):
            baskets[o].add(p)
    n = len(baskets)
    count = collections.Counter(p for b in baskets.values() for p in b)
    together = collections.Counter(pr for b in baskets.values() for pr in itertools.combinations(sorted(b), 2))
    pairs = [{"sku_a": products[a]["sku"], "sku_b": products[b]["sku"], "orders_together": k,
              "lift": round(k * n / (count[a] * count[b]), 1)}
             for (a, b), k in together.most_common() if k >= 2]

    countries = collections.Counter(orders[o]["country"] for o in orders if in_range(o, week_start, week_end))
    countries_prev = collections.Counter(orders[o]["country"] for o in orders if in_range(o, prev4_start, prev4_end))
    horizon = as_of + dt.timedelta(days=120)
    return {
        "as_of": as_of.isoformat(),
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "totals": {"this_week": totals(week_start, week_end), "prev_4w_weekly_avg": totals(prev4_start, prev4_end, 4)},
        "products": prods,
        "pairs": pairs,
        "countries": [{"country": c, "orders_this_week": countries[c], "orders_prev_4w": countries_prev[c]}
                      for c in sorted(set(countries) | set(countries_prev))],
        "calendar": [e for e in CALENDAR if dt.date.fromisoformat(e["end"]) >= as_of
                     and dt.date.fromisoformat(e["start"]) <= horizon],
        "settings": SETTINGS,
        "last_week_actions": [],
    }


if __name__ == "__main__":
    print(json.dumps(build(sys.argv[1], dt.date.fromisoformat(sys.argv[2])), ensure_ascii=False, indent=1))
