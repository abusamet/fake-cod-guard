# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Ready-to-send customer messages (English + Bangla). Drafts only:
the seller reviews and sends them; this tool never messages anyone."""
from __future__ import annotations
from .scoring import Order, RiskResult

def confirmation_message(order: Order, shop_name: str = "our shop", lang: str = "bn") -> str:
    total = f"{order.total_bdt:,.0f}"
    if lang == "en":
        return (f"Hello, this is {shop_name}. Confirming your order: {order.product or 'your item'} "
                f"x{order.quantity}, total Tk {total} (cash on delivery), "
                f"address: {order.address}, {order.district}. Reply YES to confirm, "
                f"or tell us if anything needs changing.")
    return (f"আসসালামু আলাইকুম, {shop_name} থেকে বলছি। আপনার অর্ডারটি নিশ্চিত করতে চাই: "
            f"{order.product or 'পণ্য'} x{order.quantity}, সর্বমোট {total} টাকা (ক্যাশ অন ডেলিভারি), "
            f"ঠিকানা: {order.address}, {order.district}। ঠিক থাকলে YES লিখে পাঠান, "
            f"কোনো পরিবর্তন থাকলে জানান।")

def advance_message(order: Order, result: RiskResult, shop_name: str = "our shop",
                    lang: str = "bn") -> str:
    amt = f"{result.recommended_advance_bdt:,.0f}"
    if lang == "en":
        return (f"Hello, this is {shop_name}. For this delivery we take the delivery charge "
                f"(Tk {amt}) in advance by bKash/Nagad, and the rest stays cash on delivery. "
                f"Once received we dispatch the same day. Please reply and we will share the number.")
    return (f"আসসালামু আলাইকুম, {shop_name} থেকে বলছি। এই ডেলিভারির জন্য ডেলিভারি চার্জ "
            f"{amt} টাকা বিকাশ/নগদে অগ্রিম নেওয়া হয়, বাকি টাকা ক্যাশ অন ডেলিভারি। "
            f"টাকা পেলেই আজই পাঠিয়ে দেব। রিপ্লাই দিলে নম্বরটি পাঠিয়ে দিচ্ছি।")

def hold_message(order: Order, shop_name: str = "our shop", lang: str = "bn") -> str:
    if lang == "en":
        return (f"Hello, this is {shop_name}. We could not confirm your order yet, so we are "
                f"holding it instead of sending the parcel. Reply here or call us and we will "
                f"confirm and dispatch right away.")
    return (f"আসসালামু আলাইকুম, {shop_name} থেকে বলছি। আপনার অর্ডারটি এখনো নিশ্চিত করা যায়নি, "
            f"তাই পার্সেল না পাঠিয়ে হোল্ডে রেখেছি। এখানে রিপ্লাই দিন বা কল করুন, "
            f"নিশ্চিত হলেই পাঠিয়ে দেব।")

def message_for(order: Order, result: RiskResult, shop_name: str = "our shop",
                lang: str = "bn") -> str:
    if result.decision in ("confirm_first", "ship"):
        return confirmation_message(order, shop_name, lang)
    if result.decision == "advance_required":
        return advance_message(order, result, shop_name, lang)
    return hold_message(order, shop_name, lang)
