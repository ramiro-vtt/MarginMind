import pytest
from packages.finance.metrics import profitability,simulate

def test_single_scope():
    r=profitability("2026-12","Audio")["totals"]
    assert r==dict(gross_cents=2000000,discount_cents=344000,net_cents=1656000,
        cost_cents=1290000,profit_cents=366000,margin_pct=22.1,units=210)

def test_total_and_product_reconciliation():
    r=profitability()
    assert r["totals"]["profit_cents"]==2499000
    for key in ("gross_cents","discount_cents","net_cents","cost_cents","profit_cents","units"):
        assert r["totals"][key]==sum(p[key] for p in r["products"])

def test_scenario():
    r=simulate("2026-12","Audio",15)
    assert r["delta_profit_cents"]==44000
    assert r["before"]["units"]==r["after"]["units"]

@pytest.mark.parametrize("month,category",[("2025-01","all"),("all","Other")])
def test_invalid_scope(month,category):
    with pytest.raises(ValueError):profitability(month,category)

def test_invalid_discount():
    with pytest.raises(ValueError):simulate("all","all",80)