<p align="center"><img src="assets/banner.svg" alt="fake-cod-guard banner" width="100%"></p>

<h1 align="center">fake-cod-guard</h1>

<p align="center"><strong>Screen every cash-on-delivery order before you ship — ship, confirm first, take an advance, or hold — with a reason for every point.</strong></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-c9a227" alt="License: MIT">
  <img src="https://github.com/abusamet/fake-cod-guard/actions/workflows/ci.yml/badge.svg" alt="CI">
  <img src="https://img.shields.io/badge/version-0.1.0-123a6d" alt="Version 0.1.0">
  <img src="https://img.shields.io/badge/python-3.10%2B-123a6d" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/PRs-welcome-c9a227" alt="PRs Welcome">
</p>

## Why This Exists

In Bangladesh F-commerce, an order is not yet a sale. Fake and refused COD
orders are widely reported by couriers and sellers as a top source of loss:
the ad money is spent, the parcel is packed, the rider makes the trip, and the
seller pays delivery — often return charges too — for nothing. The fixes are
known (confirm before dispatch, check the number's history, take the delivery
charge in advance from risky buyers), but applying them order-by-order by eye
does not scale, and courier-panel fraud checks mean logging into several
panels for every order.

fake-cod-guard turns that checklist into one explainable score, using **only
your own records**: your orders CSV and your delivered/returned history per
phone number. No courier scraping, no network calls, no shared blacklists,
phone numbers masked in reports.

## Key Features

- **Explainable scoring (0–100)** — every point is a named signal with a plain
  reason: serial returner, unconfirmed, unreachable, thin address, invalid
  phone, bulk quantity, no prior chat, duplicate in batch, and more. Trusted
  history, confirmation, and advance payment pull the score down.
- **Four decisions** — `ship`, `confirm_first`, `advance_required`, `hold`,
  with a recommended advance amount (delivery charge, or 20% on holds) and a
  heuristic expected return cost so you can see what a risky parcel may burn.
- **Batch screening** — screen a day's orders from CSV against your phone
  history; reports in Markdown, CSV, or JSON.
- **Ready-to-send drafts** — Bangla and English confirmation, advance-request,
  and polite hold messages. Drafts only: you review and send them.
- **BD phone handling** — `+880` / `880` / Bangla-digit normalisation and
  013–019 prefix validation.
- **Zero dependencies** — pure Python 3.10+ standard library, runs anywhere,
  fully offline. Library API plus CLI, built for AI agents too.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="fake-cod-guard architecture" width="100%"></p>

Orders and your phone history go in; signals are scored transparently; each
order leaves with a decision, the reasons behind it, and the exact message to
send next.

## Quick Start

```bash
git clone https://github.com/abusamet/fake-cod-guard.git
cd fake-cod-guard

# Screen the bundled fictional example batch
python -m fake_cod_guard batch examples/orders.csv \
  --history examples/history.csv --shop "Demo Shop" --lang en
```

Output (verified):

```text
# COD risk screening report

- Orders screened: **4**
- Decisions: advance_required=1, hold=2, ship=1
- Expected return cost (heuristic): **Tk 831.00**
- Advance to collect: **Tk 4,514.00**
```

Score a single order:

```bash
python -m fake_cod_guard check --phone 01800000002 --address Chattogram \
  --district Chattogram --total 3980 --delivery-charge 130 \
  --return-charge 130 --packing-cost 40 --confirmation unconfirmed \
  --delivered 1 --returned 4 --no-chat --shop "Demo Shop" --lang en
```

This returns JSON with `"score": 100`, `"decision": "hold"`, the full signal
list (serial returner, unconfirmed, thin address, …), a recommended advance,
and a ready-to-send hold message. Sample numbers are fictional.

Or use it as a library:

```python
from fake_cod_guard import Order, History, score_order

order = Order(order_id="ORD-1", phone="01700000001",
              address="House 12, Road 5, Dhanmondi", district="Dhaka",
              zone="inside_dhaka", product="Cotton Panjabi", total_bdt=1450,
              delivery_charge_bdt=60, confirmation="confirmed")
result = score_order(order, History("01700000001", delivered=8, returned=0))
print(result.decision, result.score)   # ship 0
```

Run the tests:

```bash
pip install pytest
python -m pytest tests/ -q   # 27 passed
```

## How Decisions Work

| Score | Decision | What to do |
|---|---|---|
| 0–24 | `ship` | Book the courier. |
| 25–49 | `confirm_first` | Send the confirmation draft / call; ship after a YES. |
| 50–74 | `advance_required` | Take the delivery charge in advance (bKash/Nagad), rest COD. |
| 75–100 | `hold` | Do not dispatch; send the hold draft and review manually. |

## Agentic Prompts & Automation

- [`prompts/system_agent.md`](prompts/system_agent.md) — system prompt for an
  AI sales/dispatch agent that screens orders and acts on each decision.
- [`prompts/automation_workflow.md`](prompts/automation_workflow.md) — the
  daily export → screen → confirm/advance → update-history loop.
- [`prompts/confirmation_scripts.md`](prompts/confirmation_scripts.md) — a
  20-second Bangla confirmation call script.

## Honest Limitations

- The score is an explainable heuristic, **not** a fraud verdict and not a
  trained model. Review flagged orders before refusing a real customer —
  riders miss calls and genuine buyers mistype addresses.
- It only knows what your own history file knows. A number with no record is
  "unknown", not "safe".
- It does not check courier fraud panels and never will scrape them; if you
  use those, treat them as one more manual input.
- Expected return cost is `score% × (delivery + return + packing)` — a
  planning heuristic, not a measured probability.
- Not published on PyPI; install from source. No users or benchmarks claimed.

## Roadmap

- Configurable signal weights via a JSON policy file.
- Return-reason tracking to learn which signals actually predict returns.
- Optional MCP server wrapper so agents can call the screener as a tool.
- Excel (`.xlsx`) order import.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep it zero-dependency, explainable,
and privacy-first; sample data must be obviously fictional.

## License

MIT — Copyright (c) 2026 Abu Samet Ibna Haque. See [LICENSE](LICENSE).
