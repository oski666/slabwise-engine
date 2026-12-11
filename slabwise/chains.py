"""Copies sold more than once (D378, scheda docs/specs/2026-12-arbitraggio.md).

Arbitrage moves the same slab from one market to another (an auction in Japan, then eBay), so one copy can appear
as two or three sales. Two helpers:

- ``cert_from_title``: the PSA cert written in a sale title, when the seller wrote it (an 8-9 digit number standing
  on its own, often after "cert" or "#"). Used on the sales read from tcgcharts, which come without a cert field.
- ``distinct_slabs``: how many different copies a group of sales is. Sales without a cert count one each; sales with
  the same cert count once. Used for the counts the site shows (sales in 90 and 30 days, Slabvalve, liquidity).

In the value model nothing new is needed: the same cert already shares its copy term q_k (METHOD §2), so the sales
of one copy do not count as independent confirmations of a new price level (P9).
"""
from __future__ import annotations

import re

# an 8-9 digit number not glued to other digits, a slash (card numbers like 4/102) or a dash (dates, item codes)
_NUM = re.compile(r"(?<![\d/\-.,])(\d{8,9})(?![\d/\-.,])")
_YEARLIKE = re.compile(r"^(19|20)\d{6}$")          # 20261108, a date written without separators


def cert_from_title(title) -> str | None:
    """The cert in the title if there is exactly one candidate; None otherwise (two numbers: ambiguous)."""
    if not isinstance(title, str) or not title:
        return None
    found = {m for m in _NUM.findall(title) if not _YEARLIKE.match(m)}
    return found.pop() if len(found) == 1 else None


def distinct_slabs(certs) -> int:
    """Number of different copies among sales whose certs are given (None / NaN / "" = unknown, counted one each)."""
    seen, n = set(), 0
    for k in certs:
        if k is None or (isinstance(k, float) and k != k) or k == "":
            n += 1
        elif k not in seen:
            seen.add(k)
            n += 1
    return n
