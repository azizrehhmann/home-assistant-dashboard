"""Hand-checked tests for calc.py (synthetic fixture). Run: python3 -m pytest tests/ista_compare tests/rabot_account"""
import importlib.util, json
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("calc", HERE.parent.parent / "ha/custom_components/ista_compare/calc.py")
calc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calc)
F = json.loads((HERE / "fixture.json").read_text())


def test_comma_parsing():
    assert calc._num("189,5") == 189.5 and calc._num("1.234,5") == 1234.5 and calc._num(7) == 7.0
    assert calc._num(None) is None and calc._num("x") is None


def test_12m_sums_and_pct():
    o = calc.compute(F)
    # 2027-02 has no average and 2026-09 no heating reading, so the 12 usable months are exactly 2026-01..2027-01 without 2026-09
    # you: 50+40.5+0+10+5+5+5+10+20+30+40+60 = 275.5 ; avg: 100+90+20+30+10+10+10+20+40+60+80+120 = 590
    assert o["you_12m"] == 275.5 and o["avg_12m"] == 590.0 and o["pct_of_avg"] == 47


def test_latest_month_skips_null_average():
    o = calc.compute(F)
    assert (o["latest_month"], o["latest_you_kwh"], o["latest_avg_kwh"]) == ("2027-01", 50.0, 100.0)


def test_monthly_oldest_first_and_capped():
    m = calc.compute(F)["monthly"]
    assert len(m) == 13 and m[0]["month"] == "2026-01" and m[-1] == {"month": "2027-02", "you_kwh": 30.0, "avg_kwh": None}
    assert [x["month"] for x in m] == sorted(x["month"] for x in m)


def test_empty_input():
    for bad in (None, {}, {"consumptions": None}, {"consumptions": [{"date": None}, None]}):
        o = calc.compute(bad)
        assert o["monthly"] == [] and o["pct_of_avg"] is None and o["latest_month"] is None
