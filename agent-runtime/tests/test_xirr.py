import datetime as dt

from app.services.xirr import CashFlow, calculate_xirr


def test_xirr_returns_none_for_invalid_cashflows() -> None:
    assert calculate_xirr([CashFlow(date=dt.date(2024, 1, 1), amount=-1000)]) is None


def test_xirr_computes_for_valid_cashflows() -> None:
    cashflows = [
        CashFlow(date=dt.date(2020, 1, 1), amount=-100000),
        CashFlow(date=dt.date(2021, 1, 1), amount=-100000),
        CashFlow(date=dt.date(2024, 1, 1), amount=280000),
    ]
    xirr = calculate_xirr(cashflows)
    assert xirr is not None
    assert -100 < xirr < 100
