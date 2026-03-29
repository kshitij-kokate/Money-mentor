from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from scipy.optimize import brentq


@dataclass
class CashFlow:
    date: dt.date
    amount: float


def _xnpv(rate: float, cashflows: list[CashFlow]) -> float:
    first = cashflows[0].date
    total = 0.0
    for cf in cashflows:
        years = (cf.date - first).days / 365.0
        total += cf.amount / ((1.0 + rate) ** years)
    return total


def calculate_xirr(cashflows: list[CashFlow]) -> float | None:
    if len(cashflows) < 2:
        return None

    positives = any(cf.amount > 0 for cf in cashflows)
    negatives = any(cf.amount < 0 for cf in cashflows)
    if not positives or not negatives:
        return None

    ordered = sorted(cashflows, key=lambda x: x.date)

    try:
        low, high = -0.9999, 10.0
        f_low = _xnpv(low, ordered)
        f_high = _xnpv(high, ordered)

        if f_low == 0:
            return round(low * 100, 2)
        if f_high == 0:
            return round(high * 100, 2)

        # Expand upper bound for uncommon long-dated multi-bagger cashflows.
        expansions = 0
        while f_low * f_high > 0 and expansions < 5:
            high *= 2
            f_high = _xnpv(high, ordered)
            expansions += 1

        if f_low * f_high > 0:
            return None

        root = brentq(lambda r: _xnpv(r, ordered), low, high, maxiter=1000)
        return round(root * 100.0, 2)
    except Exception:
        return None
