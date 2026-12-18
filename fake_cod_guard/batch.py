# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""CSV batch screening: orders + the seller's own phone history."""
from __future__ import annotations
import csv, io, json
from collections import Counter
from .phone import normalize_phone
from .scoring import Order, History, score_order
from .messages import message_for

def _f(row, key, default=0.0):
    try:
        return float(str(row.get(key, "")).replace(",", "") or default)
    except ValueError:
        return default

def _i(row, key, default=0):
    try:
        return int(float(str(row.get(key, "")).replace(",", "") or default))
    except ValueError:
        return default

def parse_history(text: str) -> dict:
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        phone = normalize_phone(row.get("phone", ""))
        if phone:
            out[phone] = History(phone=phone, delivered=_i(row, "delivered"),
                                 returned=_i(row, "returned"), cancelled=_i(row, "cancelled"))
    return out

def parse_orders(text: str) -> list:
    orders = []
    for n, row in enumerate(csv.DictReader(io.StringIO(text)), 1):
        orders.append(Order(
            order_id=(row.get("order_id") or f"ORD-{n}").strip(),
            phone=(row.get("phone") or "").strip(),
            customer_name=(row.get("customer_name") or "").strip(),
            address=(row.get("address") or "").strip(),
            district=(row.get("district") or "").strip(),
            zone=(row.get("zone") or "outside_dhaka").strip().lower(),
            product=(row.get("product") or "").strip(),
            quantity=max(1, _i(row, "quantity", 1)),
            total_bdt=_f(row, "total_bdt"),
            delivery_charge_bdt=_f(row, "delivery_charge_bdt"),
            return_charge_bdt=_f(row, "return_charge_bdt"),
            packing_cost_bdt=_f(row, "packing_cost_bdt"),
            confirmation=(row.get("confirmation") or "unconfirmed").strip().lower(),
            advance_paid_bdt=_f(row, "advance_paid_bdt"),
            chat_before_order=str(row.get("chat_before_order", "yes")).strip().lower()
                not in ("no", "false", "0", ""),
        ))
    return orders

def screen_batch(orders: list, history: dict, shop_name: str = "our shop",
                 lang: str = "bn") -> list:
    counts = Counter(normalize_phone(o.phone) for o in orders if normalize_phone(o.phone))
    rows = []
    for order in orders:
        phone = normalize_phone(order.phone)
        result = score_order(order, history.get(phone),
                             duplicate_in_batch=counts.get(phone, 0) > 1)
        rows.append({"order": order, "result": result,
                     "message": message_for(order, result, shop_name, lang)})
    return rows

def summary(rows: list) -> dict:
    decisions = Counter(r["result"].decision for r in rows)
    return {
        "orders": len(rows),
        "decisions": dict(decisions),
        "expected_return_cost_bdt": round(sum(r["result"].expected_return_cost_bdt for r in rows), 2),
        "advance_to_collect_bdt": round(sum(r["result"].recommended_advance_bdt for r in rows), 2),
    }

def render_csv(rows: list) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["order_id", "phone_masked", "score", "decision",
                "recommended_advance_bdt", "expected_return_cost_bdt", "signals", "message"])
    for r in rows:
        res = r["result"]
        w.writerow([res.order_id, res.phone_masked, res.score, res.decision,
                    res.recommended_advance_bdt, res.expected_return_cost_bdt,
                    "; ".join(f"{s.code}({s.points:+d})" for s in res.signals), r["message"]])
    return buf.getvalue()

def render_json(rows: list) -> str:
    return json.dumps({"summary": summary(rows),
                       "results": [{**r["result"].to_dict(), "message": r["message"]}
                                   for r in rows]}, ensure_ascii=False, indent=2)

def render_markdown(rows: list, lang: str = "en") -> str:
    s = summary(rows)
    lines = ["# COD risk screening report", "",
             f"- Orders screened: **{s['orders']}**",
             f"- Decisions: " + ", ".join(f"{k}={v}" for k, v in sorted(s["decisions"].items())),
             f"- Expected return cost (heuristic): **Tk {s['expected_return_cost_bdt']:,.2f}**",
             f"- Advance to collect: **Tk {s['advance_to_collect_bdt']:,.2f}**", "",
             "| Order | Phone | Score | Decision | Advance (Tk) | Why |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        res = r["result"]
        why = "; ".join(s2.detail for s2 in res.signals) or "No risk signals."
        lines.append(f"| {res.order_id} | {res.phone_masked} | {res.score} | {res.decision} "
                     f"| {res.recommended_advance_bdt:,.0f} | {why} |")
    lines += ["", "> Scores are an explainable heuristic from your own data, not a fraud verdict. "
              "Review flagged orders before refusing a real customer."]
    return "\n".join(lines) + "\n"
