"""Hand-checked tests for calc.py. Synthetic data: price 30 ct/kWh, base 4 EUR/month, Abschlag 60 EUR. Run: python3 -m pytest tests/rabot_account"""
import copy, importlib.util, json
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("calc", HERE.parent.parent / "ha/custom_components/rabot_account/calc.py")
calc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calc)
F = json.loads((HERE / "fixture.json").read_text())
run = lambda f=F, today=date(2026, 6, 15): calc.compute(f["metering"], f["billing"], today)


def test_readings():
    o = run()
    assert (o["meter_reading"], o["reading_date"]) == (1520, "2026-06-12")
    # nearest reading >= 25 days before 06-12 is 05-01: (1520-1100)/42 = 10.0 (the 9-day gap 06-03..06-12 would give 7.78)
    assert o["daily_consumption"] == 10.0 and o["period_start"] == "2026-05-01"
    assert len(o["recent_readings"]) == 8 and o["recent_readings"][0] == {"date": "2026-06-12", "kwh": 1520}


def test_rates_and_month_cost():
    o = run()
    assert (o["working_price"], o["base_fee"], o["exchange_price"]) == (30.0, 4.0, 10.0)
    assert o["month_cost_to_date"] == 47.0  # 15 d * 10 kWh * 0.30 + 4 * 15/30
    assert o["month_cost_forecast"] == 94.0 and o["forecast_kwh"] == 300.0  # 30 * 10 * 0.30 + 4


def test_pending_settlement():
    o = run()
    # Jan, Feb (multi-month settlement) and Mar (settlement with empty monthlyCosts) are settled; Apr, May are not.
    # Apr actual 400 kWh -> 400*.3+4 = 124, prepaid 60 -> +64. May: actual 109 (beats the forecast entry), -> +49.
    assert [m["month"] for m in o["pending_months"]] == ["2026-04", "2026-05"]
    assert [m["delta"] for m in o["pending_months"]] == [64.0, 49.0] and o["pending_settlement"] == 113.0
    assert o["current_month_expected_delta"] == 34.0  # June forecast 94 - 60


def test_pending_uses_reading_estimate_when_no_actual():
    f = copy.deepcopy(F)
    for i in f["billing"]["invoices"]:
        for l in i["lineItems"]:
            l["monthlyCosts"] = [m for m in l["monthlyCosts"] if (m["year"], m["month"], m["source"]) != (2026, 5, "actual")]
    o = run(f)
    # May estimate from readings: 05-01 1100 -> 06-01 1400 = 300 kWh -> 300*.3+4 = 94; delta 34; Apr stays 64
    may = o["pending_months"][1]
    assert (may["source"], may["cost"], may["delta"]) == ("estimate", 94.0, 34.0) and o["pending_settlement"] == 98.0


def test_next_month_extrapolates_and_falls_back_on_price():
    o = run(today=date(2026, 7, 5))
    # July has no entry: price falls back to June (30 / 4). to_date: 5*10*.3 + 4*5/31 = 15.645 -> 15.65
    assert o["month_cost_to_date"] == 15.65 and o["current_month_expected_delta"] is None
    # June now ended, no actual: 06-01 1400 -> 07-01 = 1520 + 10*19 = 1710 -> 310 kWh -> 93 + 4 = 97; prepaid 60 -> +37
    assert o["pending_months"][-1]["delta"] == 37.0 and o["pending_settlement"] == 150.0


def test_abschlag_and_recommendation():
    o = run()
    assert (o["abschlag"], o["abschlag_month"]) == (60.0, "2026-06")
    # actual ended months: Jan 64, Feb 65.5, Apr 124, May 109 -> newest 3 = 65.5+124+109 = 298.5 / 3 = 99.5 -> 100
    assert o["recommended_abschlag"] == 100


def test_invoices():
    o = run()
    assert o["open_balance"] == 60.0
    assert o["overdue_invoices"] == [{"due_date": "2026-06-01", "amount": 60.0, "status": "overdue"}]
    # paid in 2026: 60 (Feb) + 69.5 + 60 (Apr) + 50 = 239.5; the Jan invoice was paid 2025-12-30, the June one is open
    assert o["paid_this_year"] == 239.5
    assert (o["last_invoice"], o["sent_date"], o["invoice_type"], o["status"]) == (60.0, "2026-05-20", "prePayment", "reminded")


def test_monthly_history():
    h = {m["month"]: m for m in run()["monthly_history"]}
    assert list(h) == ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
    assert (h["2026-02"]["kwh"], h["2026-02"]["cost"], h["2026-02"]["settled"]) == (205, 65.5, True)
    # March: settled with empty monthlyCosts -> settlement amount 50, kWh from readings 500 -> 800
    assert (h["2026-03"]["cost"], h["2026-03"]["kwh"], h["2026-03"]["source"]) == (50.0, 300.0, "settlement")
    assert (h["2026-05"]["cost"], h["2026-05"]["prepaid"], h["2026-05"]["settled"]) == (109.0, 60.0, False)
    assert (h["2026-06"]["cost"], h["2026-06"]["kwh"], h["2026-06"]["source"]) == (94.0, 300.0, "forecast")


def test_empty_payloads_do_not_crash():
    o = calc.compute({}, {}, date(2026, 6, 15))
    assert o["month_cost_forecast"] is None and o["pending_settlement"] == 0 and o["monthly_history"] == []


def test_null_fields_from_live_api():
    # the live API sends null (not []) for some lists and breakdowns
    b = copy.deepcopy(F["billing"])
    b["invoices"][0]["lineItems"][0]["monthlyCosts"] = None
    b["invoices"].append({"invoiceType": "prePayment", "invoiceDueDate": "2026-01-01", "invoicedTotalInEuroGross": 0,
                          "remainingInEuroGross": 0, "lineItems": None, "latestPaymentStatus": None})
    for inv in b["invoices"]:
        for line in inv.get("lineItems") or []:
            for m in line.get("monthlyCosts") or []:
                m["basePriceBreakdown"] = None
                m["workingPriceBreakdown"] = None
    out = calc.compute(F["metering"], b, date(2026, 6, 15))
    assert out["month_cost_forecast"] is not None
