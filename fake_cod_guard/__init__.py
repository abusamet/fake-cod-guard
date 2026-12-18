# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""fake-cod-guard: explainable pre-dispatch COD risk screening."""
from .phone import normalize_phone, is_valid_bd_mobile, mask_phone
from .scoring import Order, History, Signal, RiskResult, score_order
from .messages import confirmation_message, advance_message, hold_message, message_for
from .batch import parse_orders, parse_history, screen_batch, summary

__version__ = "0.1.0"
__all__ = ["normalize_phone", "is_valid_bd_mobile", "mask_phone", "Order", "History",
           "Signal", "RiskResult", "score_order", "confirmation_message",
           "advance_message", "hold_message", "message_for", "parse_orders",
           "parse_history", "screen_batch", "summary", "__version__"]
