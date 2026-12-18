# SPDX-License-Identifier: MIT
import csv, io, json, subprocess, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fake_cod_guard import (normalize_phone, is_valid_bd_mobile, mask_phone,
    Order, History, score_order, confirmation_message, advance_message,
    parse_orders, parse_history, screen_batch, summary)
from fake_cod_guard.batch import render_csv, render_json, render_markdown

ROOT = Path(__file__).resolve().parents[1]

def good_order(**kw):
    base = dict(order_id="T1", phone="01700000001", address="House 12, Road 5, Dhanmondi",
                district="Dhaka", zone="inside_dhaka", product="Panjabi", quantity=1,
                total_bdt=1450, delivery_charge_bdt=60, return_charge_bdt=60,
                packing_cost_bdt=30, confirmation="confirmed")
    base.update(kw); return Order(**base)

# phone
@pytest.mark.parametrize("raw,expected", [
    ("01700000001", "01700000001"), ("+8801700000001", "01700000001"),
    ("8801700000001", "01700000001"), ("01700-000001", "01700000001"),
    ("০১৭০০০০০০০১", "01700000001"), ("12345", ""), ("", ""), ("02700000001", "")])
def test_normalize(raw, expected):
    assert normalize_phone(raw) == expected

def test_valid_prefix():
    assert is_valid_bd_mobile("01900000003")
    assert not is_valid_bd_mobile("01200000001")
    assert not is_valid_bd_mobile("12345")

def test_mask():
    assert mask_phone("01700000001") == "01700****01"
    assert mask_phone("bad") == "***"

# scoring
def test_trusted_confirmed_ships():
    r = score_order(good_order(), History("01700000001", delivered=8, returned=0))
    assert r.decision == "ship" and r.score == 0
    assert r.recommended_advance_bdt == 0

def test_serial_returner_flagged():
    r = score_order(good_order(confirmation="unconfirmed", zone="outside_dhaka"),
                    History("01700000001", delivered=1, returned=4))
    codes = {s.code for s in r.signals}
    assert "serial_returner" in codes and "many_returns" in codes
    assert r.decision in ("advance_required", "hold")

def test_invalid_phone_and_refused_holds():
    r = score_order(good_order(phone="123", confirmation="refused"))
    assert r.decision == "hold" and r.score >= 75

def test_unreachable_adds_risk():
    a = score_order(good_order(confirmation="confirmed"))
    b = score_order(good_order(confirmation="unreachable"))
    assert b.score > a.score

def test_thin_address_and_no_district():
    r = score_order(good_order(address="Dhaka", district=""))
    codes = {s.code for s in r.signals}
    assert "thin_address" in codes and "no_district" in codes

def test_advance_paid_reduces_risk():
    base = dict(confirmation="unconfirmed", zone="outside_dhaka")
    a = score_order(good_order(**base))
    b = score_order(good_order(advance_paid_bdt=60, **base))
    assert b.score < a.score

def test_recommended_advance_is_delivery_charge():
    r = score_order(good_order(confirmation="unreachable", zone="outside_dhaka",
                               address="X", district="", delivery_charge_bdt=130),
                    History("01700000001", delivered=1, returned=4))
    assert r.decision in ("advance_required", "hold")
    assert r.recommended_advance_bdt >= 130

def test_expected_return_cost_scales_with_score():
    low = score_order(good_order(), History("01700000001", 8, 0))
    high = score_order(good_order(phone="bad", confirmation="refused"))
    assert high.expected_return_cost_bdt > low.expected_return_cost_bdt >= 0

def test_score_bounds():
    r = score_order(good_order(phone="bad", confirmation="refused", address="",
                               district="", quantity=9, total_bdt=99999,
                               chat_before_order=False, zone="outside_dhaka"),
                    History("x", delivered=0, returned=9), duplicate_in_batch=True)
    assert 0 <= r.score <= 100

def test_signals_explain_points():
    r = score_order(good_order(confirmation="unconfirmed"))
    assert all(s.detail for s in r.signals)
    assert r.score == max(0, min(100, sum(s.points for s in r.signals)))

# messages
def test_messages_bn_and_en():
    o = good_order()
    assert "YES" in confirmation_message(o, "Demo Shop", "bn")
    assert "Demo Shop" in confirmation_message(o, "Demo Shop", "en")
    r = score_order(good_order(confirmation="unreachable", address="X", district="",
                               delivery_charge_bdt=130), History("01700000001", 1, 4))
    assert "130" in advance_message(o, r, "Demo Shop", "en") or r.recommended_advance_bdt != 130

# batch
def test_batch_examples():
    orders = parse_orders((ROOT / "examples/orders.csv").read_text(encoding="utf-8"))
    history = parse_history((ROOT / "examples/history.csv").read_text(encoding="utf-8"))
    rows = screen_batch(orders, history, "Demo Shop", "en")
    assert len(rows) == 4
    by_id = {r["result"].order_id: r["result"] for r in rows}
    assert by_id["ORD-1001"].decision == "ship"
    assert by_id["ORD-1004"].decision == "hold"
    s = summary(rows)
    assert s["orders"] == 4 and sum(s["decisions"].values()) == 4

def test_duplicate_detection():
    text = ("order_id,phone,address,district,zone,total_bdt,delivery_charge_bdt,confirmation\n"
            "A,01700000001,\"House 1 Road 2\",Dhaka,inside_dhaka,500,60,confirmed\n"
            "B,01700000001,\"House 1 Road 2\",Dhaka,inside_dhaka,500,60,confirmed\n")
    rows = screen_batch(parse_orders(text), {})
    assert all(any(s.code == "duplicate_in_batch" for s in r["result"].signals) for r in rows)

def test_renders():
    orders = parse_orders((ROOT / "examples/orders.csv").read_text(encoding="utf-8"))
    rows = screen_batch(orders, {}, "Demo Shop", "en")
    assert list(csv.reader(io.StringIO(render_csv(rows))))[0][0] == "order_id"
    assert json.loads(render_json(rows))["summary"]["orders"] == 4
    assert "COD risk screening" in render_markdown(rows)

def test_history_parsing_ignores_bad_rows():
    h = parse_history("phone,delivered,returned\nbad,1,1\n01700000001,3,1\n")
    assert list(h) == ["01700000001"] and h["01700000001"].return_rate == 0.25

# CLI
def test_cli_check():
    out = subprocess.run([sys.executable, "-m", "fake_cod_guard", "check",
                          "--phone", "01700000001", "--address", "House 12, Road 5",
                          "--district", "Dhaka", "--zone", "inside_dhaka",
                          "--total", "1450", "--delivery-charge", "60",
                          "--confirmation", "confirmed", "--delivered", "8",
                          "--lang", "en"], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout)
    assert data["decision"] == "ship" and data["phone_masked"] == "01700****01"

def test_cli_batch_md():
    out = subprocess.run([sys.executable, "-m", "fake_cod_guard", "batch",
                          "examples/orders.csv", "--history", "examples/history.csv",
                          "--shop", "Demo Shop", "--lang", "en"],
                         cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "ORD-1001" in out.stdout and "ship" in out.stdout
