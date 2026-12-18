# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Bangladeshi mobile number normalisation and validation."""
from __future__ import annotations
import re

_VALID_PREFIXES = {"013","014","015","016","017","018","019"}

def normalize_phone(raw: str) -> str:
    """Return canonical 01XXXXXXXXX form, or '' if it cannot be one."""
    if not raw:
        return ""
    digits = re.sub(r"\D", "", str(raw))
    # Convert Bangla digits if present in original
    bangla = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
    if not digits:
        digits = re.sub(r"\D", "", str(raw).translate(bangla))
    else:
        # digits may have dropped Bangla digits; re-extract after translation
        digits = re.sub(r"\D", "", str(raw).translate(bangla))
    if digits.startswith("880") and len(digits) == 13:
        digits = "0" + digits[3:]
    elif digits.startswith("88") and len(digits) == 12:
        digits = "0" + digits[2:]
    if len(digits) == 11 and digits.startswith("01"):
        return digits
    return ""

def is_valid_bd_mobile(raw: str) -> bool:
    phone = normalize_phone(raw)
    return bool(phone) and phone[:3] in _VALID_PREFIXES

def mask_phone(raw: str) -> str:
    phone = normalize_phone(raw)
    if not phone:
        return "***"
    return phone[:5] + "****" + phone[-2:]
