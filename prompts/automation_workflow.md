# Automation workflow — daily dispatch screening

1. Export today's orders to `orders.csv` (columns in `examples/orders.csv`).
2. Keep `history.csv` updated from your own delivery outcomes
   (phone, delivered, returned, cancelled).
3. Run:
   `python -m fake_cod_guard batch orders.csv --history history.csv --shop "Your Shop" --lang bn --format md --out report.md`
4. Ship `ship` rows. Send confirmation drafts to `confirm_first` rows and
   re-screen after replies (set `confirmation=confirmed`).
5. Request advances for `advance_required` rows; re-screen with
   `advance_paid_bdt` filled in once received.
6. Keep `hold` rows out of the courier booking; review them manually.
7. After delivery outcomes arrive, update `history.csv` — the screener gets
   smarter only from your own records.
