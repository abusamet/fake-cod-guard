# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Explainable pre-dispatch COD risk scoring.

Every point is attached to a named signal so a seller (or an AI agent)
can see *why* an order was flagged. No black box, no courier scraping:
history comes only from the seller's own records.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from .phone import normalize_phone, is_valid_bd_mobile, mask_phone

CONFIRMATION_STATES = {"confirmed", "unconfirmed", "unreachable", "refused"}

@dataclass
class Order:
    order_id: str
    phone: str
    customer_name: str = ""
    address: str = ""
    district: str = ""
    zone: str = "outside_dhaka"          # inside_dhaka | outside_dhaka
    product: str = ""
    quantity: int = 1
    total_bdt: float = 0.0
    delivery_charge_bdt: float = 0.0
    return_charge_bdt: float = 0.0
    packing_cost_bdt: float = 0.0
    confirmation: str = "unconfirmed"    # confirmed|unconfirmed|unreachable|refused
    advance_paid_bdt: float = 0.0
    chat_before_order: bool = True

@dataclass
class History:
    phone: str
    delivered: int = 0
    returned: int = 0
    cancelled: int = 0
    @property
    def total(self) -> int:
        return self.delivered + self.returned
    @property
    def return_rate(self) -> float:
        return self.returned / self.total if self.total else 0.0

@dataclass
class Signal:
    code: str
    points: int
    detail: str

@dataclass
class RiskResult:
    order_id: str
    phone_masked: str
    score: int
    decision: str            # ship | confirm_first | advance_required | hold
    signals: list = field(default_factory=list)
    recommended_advance_bdt: float = 0.0
    expected_return_cost_bdt: float = 0.0
    def to_dict(self) -> dict:
        return asdict(self)

_ADDRESS_HINTS = ("road", "rd", "house", "block", "sector", "village", "para",
                  "bazar", "market", "school", "mosque", "রোড", "বাসা", "ব্লক", "গ্রাম", "বাজার")

def score_order(order: Order, history: History | None = None,
                duplicate_in_batch: bool = False) -> RiskResult:
    signals: list[Signal] = []
    def add(code, points, detail):
        if points:
            signals.append(Signal(code, points, detail))

    if not is_valid_bd_mobile(order.phone):
        add("invalid_phone", 50, "Phone is not a valid 11-digit Bangladeshi mobile number.")
    # --- seller's own delivery history for this number ---
    if history is None or history.total == 0:
        add("no_history", 10, "No past delivery record for this number in your own data.")
    else:
        if history.total >= 3 and history.return_rate >= 0.5:
            add("serial_returner", 35, f"{history.returned} of {history.total} past parcels returned.")
        elif history.total >= 3 and history.return_rate >= 0.3:
            add("high_return_rate", 20, f"Return rate {history.return_rate:.0%} over {history.total} parcels.")
        if history.returned >= 3:
            add("many_returns", 10, f"{history.returned} past returns on this number.")
        if history.delivered >= 5 and history.returned == 0:
            add("trusted_buyer", -20, f"{history.delivered} delivered, 0 returned.")
        elif history.delivered >= 3 and history.return_rate < 0.2:
            add("good_history", -10, f"{history.delivered} delivered, {history.returned} returned.")
    # --- confirmation ---
    conf = (order.confirmation or "unconfirmed").lower()
    if conf == "refused":
        add("confirmation_refused", 60, "Customer refused on the confirmation call/message.")
    elif conf == "unreachable":
        add("unreachable", 35, "Customer could not be reached for confirmation.")
    elif conf == "unconfirmed":
        add("unconfirmed", 20, "Order not yet confirmed by call or message reply.")
    elif conf == "confirmed":
        add("confirmed", -10, "Customer confirmed product, total and address.")
    # --- address quality ---
    addr = (order.address or "").strip()
    if len(addr) < 15:
        add("thin_address", 20, "Address is too short for a rider to find reliably.")
    elif not any(h in addr.lower() for h in _ADDRESS_HINTS):
        add("no_landmark", 10, "Address has no house/road/block/landmark hint.")
    if not (order.district or "").strip():
        add("no_district", 10, "District/area missing.")
    # --- order shape ---
    if order.total_bdt >= 5000:
        add("high_value", 10, "High-value first order (Tk 5,000+).")
    elif order.total_bdt >= 3000:
        add("mid_value", 5, "Order value Tk 3,000+.")
    if order.quantity >= 5:
        add("bulk_quantity", 10, f"Quantity {order.quantity} in one COD order.")
    if (order.zone or "").lower() == "outside_dhaka":
        add("outside_dhaka", 5, "Outside-Dhaka delivery: return trip costs more.")
    if not order.chat_before_order:
        add("no_chat", 10, "Ordered with no prior chat/questions.")
    if duplicate_in_batch:
        add("duplicate_in_batch", 15, "Same number appears more than once in this batch.")
    # --- advance already paid lowers risk ---
    if order.advance_paid_bdt > 0 and order.delivery_charge_bdt > 0 \
            and order.advance_paid_bdt >= order.delivery_charge_bdt:
        add("advance_paid", -25, "Delivery charge paid in advance.")
    elif order.advance_paid_bdt > 0:
        add("partial_advance", -10, "Partial advance paid.")

    score = max(0, min(100, sum(s.points for s in signals)))
    if score < 25:
        decision = "ship"
    elif score < 50:
        decision = "confirm_first"
    elif score < 75:
        decision = "advance_required"
    else:
        decision = "hold"

    advance = 0.0
    if decision == "advance_required":
        advance = float(order.delivery_charge_bdt or 0)
    elif decision == "hold":
        advance = round(max(float(order.delivery_charge_bdt or 0), 0.2 * float(order.total_bdt or 0)), 2)
    if order.advance_paid_bdt >= advance and advance:
        advance = 0.0

    return_cost = float(order.delivery_charge_bdt or 0) + float(order.return_charge_bdt or 0) \
        + float(order.packing_cost_bdt or 0)
    expected = round((score / 100.0) * return_cost, 2)
    return RiskResult(order_id=order.order_id, phone_masked=mask_phone(order.phone),
                      score=score, decision=decision, signals=signals,
                      recommended_advance_bdt=advance,
                      expected_return_cost_bdt=expected)
