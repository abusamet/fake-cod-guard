# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Command line interface: check one order, or screen a CSV batch."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .scoring import Order, History, score_order
from .messages import message_for
from .batch import parse_orders, parse_history, screen_batch, render_csv, render_json, render_markdown, summary

def _check(args) -> int:
    order = Order(order_id=args.order_id, phone=args.phone, customer_name=args.name,
                  address=args.address, district=args.district, zone=args.zone,
                  product=args.product, quantity=args.quantity, total_bdt=args.total,
                  delivery_charge_bdt=args.delivery_charge, return_charge_bdt=args.return_charge,
                  packing_cost_bdt=args.packing_cost, confirmation=args.confirmation,
                  advance_paid_bdt=args.advance_paid,
                  chat_before_order=not args.no_chat)
    history = None
    if args.delivered or args.returned:
        from .phone import normalize_phone
        history = History(phone=normalize_phone(args.phone),
                          delivered=args.delivered, returned=args.returned)
    result = score_order(order, history)
    payload = {**result.to_dict(), "message": message_for(order, result, args.shop, args.lang)}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0

def _batch(args) -> int:
    orders = parse_orders(Path(args.orders).read_text(encoding="utf-8"))
    history = parse_history(Path(args.history).read_text(encoding="utf-8")) if args.history else {}
    rows = screen_batch(orders, history, args.shop, args.lang)
    text = {"csv": render_csv, "json": render_json,
            "md": lambda r: render_markdown(r, args.lang)}[args.format](rows)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(json.dumps(summary(rows), ensure_ascii=False))
    else:
        sys.stdout.write(text)
    return 0

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="fake-cod-guard",
        description="Screen COD orders before dispatch: ship, confirm, advance, or hold.")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="Score a single order")
    c.add_argument("--phone", required=True)
    c.add_argument("--order-id", default="ORD-1")
    c.add_argument("--name", default="")
    c.add_argument("--address", default="")
    c.add_argument("--district", default="")
    c.add_argument("--zone", choices=["inside_dhaka", "outside_dhaka"], default="outside_dhaka")
    c.add_argument("--product", default="")
    c.add_argument("--quantity", type=int, default=1)
    c.add_argument("--total", type=float, default=0.0)
    c.add_argument("--delivery-charge", type=float, default=0.0)
    c.add_argument("--return-charge", type=float, default=0.0)
    c.add_argument("--packing-cost", type=float, default=0.0)
    c.add_argument("--confirmation", choices=["confirmed", "unconfirmed", "unreachable", "refused"],
                   default="unconfirmed")
    c.add_argument("--advance-paid", type=float, default=0.0)
    c.add_argument("--delivered", type=int, default=0, help="Past delivered parcels for this number (your records)")
    c.add_argument("--returned", type=int, default=0, help="Past returned parcels for this number (your records)")
    c.add_argument("--no-chat", action="store_true")
    c.add_argument("--shop", default="our shop")
    c.add_argument("--lang", choices=["bn", "en"], default="bn")
    c.set_defaults(func=_check)
    b = sub.add_parser("batch", help="Screen a CSV of orders")
    b.add_argument("orders", help="Orders CSV (see examples/orders.csv)")
    b.add_argument("--history", help="Phone history CSV (see examples/history.csv)")
    b.add_argument("--format", choices=["csv", "json", "md"], default="md")
    b.add_argument("--out", help="Write report to this file instead of stdout")
    b.add_argument("--shop", default="our shop")
    b.add_argument("--lang", choices=["bn", "en"], default="bn")
    b.set_defaults(func=_batch)
    args = p.parse_args(argv)
    return args.func(args)

if __name__ == "__main__":
    raise SystemExit(main())
