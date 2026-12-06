"""Pure money logic (no Home Assistant imports): Rabot payloads + today -> flat dict of sensor values."""
from __future__ import annotations

import calendar
import math
from datetime import date


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def _ym(d: date) -> tuple[int, int]:
    return d.year, d.month


def _next(k: tuple[int, int]) -> tuple[int, int]:
    return (k[0] + (k[1] == 12), k[1] % 12 + 1)


def _label(k: tuple[int, int]) -> str:
    return f"{k[0]}-{k[1]:02d}"


def _r(v, n=2):
    return None if v is None else round(v, n)


def compute(metering: dict, billing: dict, today: date) -> dict:
    # --- readings (ascending, one per date) ---
    readings = sorted({_d(r["readingDate"]): r["readingValueInKwh"] for r in metering.get("meterReadingHistory") or []}.items())
    out: dict = {}
    daily = None
    if readings:
        (d1, k1), old = readings[-1], [r for r in readings[:-1] if (readings[-1][0] - r[0]).days >= 25]
        out["meter_reading"], out["reading_date"] = k1, d1.isoformat()
        out["recent_readings"] = [{"date": d.isoformat(), "kwh": k} for d, k in reversed(readings[-12:])]
        if len(readings) > 1:
            d0, k0 = (old or readings)[-1 if old else 0]  # nearest reading spanning >= 25 days, else the oldest
            daily = (k1 - k0) / (d1 - d0).days
            out["period_start"], out["period_end"] = d0.isoformat(), d1.isoformat()
    out["daily_consumption"] = _r(daily)

    def reading_at(d: date):
        if not readings or d < readings[0][0]:
            return None
        if d >= readings[-1][0]:
            return None if daily is None else readings[-1][1] + daily * (d - readings[-1][0]).days
        for (da, ka), (db, kb) in zip(readings, readings[1:]):
            if da <= d <= db:
                return ka + (kb - ka) * (d - da).days / (db - da).days

    # --- billing index ---
    months, prepay, settled, settle_cost = {}, {}, set(), {}
    invoices = billing.get("invoices") or []
    for inv in invoices:
        for line in inv.get("lineItems") or []:
            k = _ym(_d(line["periodFrom"]))
            if line["type"] == "prePayment":
                prepay[k] = line["chargedAmountInEuroGross"]
            else:
                settled.add(k)
                if not line.get("monthlyCosts"):
                    settle_cost[k] = line["chargedAmountInEuroGross"]
            for m in line.get("monthlyCosts") or []:
                mk = (m["year"], m["month"])
                if line["type"] == "settlement":
                    settled.add(mk)
                if mk not in months or (m["source"] == "actual" and months[mk]["source"] != "actual"):
                    months[mk] = m

    cur = _ym(today)
    rate = months.get(cur)
    if not rate or rate.get("effectiveWorkingPriceInCentPerKwhGross") is None:
        rate = next((months[k] for k in sorted(months, reverse=True) if months[k].get("effectiveWorkingPriceInCentPerKwhGross") is not None), None)
    price = rate and rate["effectiveWorkingPriceInCentPerKwhGross"]
    base = rate and (rate.get("basePriceBreakdown") or {}).get("totalInEuroPerMonthGross")
    out["working_price"] = price
    out["exchange_price"] = rate and (rate.get("workingPriceBreakdown") or {}).get("exchangePriceInCentPerKwhGross")
    out["base_fee"] = base

    dim = calendar.monthrange(*cur)[1]
    fc = None
    if daily is not None and price is not None:
        out["month_cost_to_date"] = _r(today.day * daily * price / 100 + (base or 0) * today.day / dim)
        out["forecast_kwh"] = _r(dim * daily)
        fc = dim * daily * price / 100 + (base or 0)
    out["month_cost_forecast"] = _r(fc)

    def info(k):
        """(kwh, cost, source) for an ended month: billed actual, else settlement amount, else meter-reading estimate."""
        e = months.get(k)
        if e and e["source"] == "actual":
            return e["consumptionInKwh"], e["energyCostInEuroGross"], "actual"
        a, b = reading_at(date(*k, 1)), reading_at(date(*_next(k), 1))
        kwh = None if a is None or b is None else b - a
        if k in settle_cost:
            return kwh, settle_cost[k], "settlement"
        p = e if e and e.get("effectiveWorkingPriceInCentPerKwhGross") is not None else rate
        if kwh is None or p is None:
            return None
        return kwh, kwh * p["effectiveWorkingPriceInCentPerKwhGross"] / 100 + ((p.get("basePriceBreakdown") or {}).get("totalInEuroPerMonthGross") or 0), "estimate"

    # --- pending settlement: ended months that were prepaid but not yet settled ---
    pend = []
    for k in sorted(prepay):
        i = info(k) if k < cur and k not in settled else None
        if i and i[1] is not None:
            pend.append({"month": _label(k), "cost": _r(i[1]), "prepaid": prepay[k], "delta": _r(i[1] - prepay[k]), "source": i[2]})
    out["pending_settlement"] = _r(sum(p["delta"] for p in pend))
    out["pending_months"] = pend
    out["current_month_expected_delta"] = _r(fc - prepay[cur]) if fc is not None and cur in prepay else None

    # --- history for the dashboard bars ---
    hist = []
    for k in sorted(set(prepay) | set(months) | {cur}):
        if k > cur:
            continue
        if k == cur:
            i = (dim * daily, fc, "forecast") if fc is not None else None
        else:
            i = info(k)
        if i and i[1] is not None:
            hist.append({"month": _label(k), "kwh": _r(i[0], 1), "cost": _r(i[1]), "prepaid": prepay.get(k, 0), "settled": k in settled, "source": i[2]})
    out["monthly_history"] = hist[-13:]

    if prepay:
        k = max(prepay)
        out["abschlag"], out["abschlag_month"] = prepay[k], _label(k)
    act = [months[k]["energyCostInEuroGross"] for k in sorted(months, reverse=True) if k < cur and months[k]["source"] == "actual"][:3]
    out["recommended_abschlag"] = math.ceil(sum(act) / len(act)) if act else None

    # --- invoices ---
    unpaid = [i for i in invoices if i.get("remainingInEuroGross", 0) > 0 and i.get("paymentStatus") != "paid"]
    out["open_balance"] = _r(sum(i["remainingInEuroGross"] for i in unpaid))
    out["overdue_invoices"] = [{"due_date": i["invoiceDueDate"][:10], "amount": i["remainingInEuroGross"], "status": (i.get("latestPaymentStatus") or {}).get("status")}
                               for i in unpaid if (i.get("latestPaymentStatus") or {}).get("status") == "overdue" or _d(i["invoiceDueDate"]) < today]
    out["paid_this_year"] = _r(sum(i["invoicedTotalInEuroGross"] - i["remainingInEuroGross"] for i in invoices
                                   if ((i.get("latestPaymentStatus") or {}).get("paidDate") or "")[:4] == str(today.year)))
    if invoices:
        li = max(invoices, key=lambda i: i.get("invoiceSentDate") or "")
        out.update(last_invoice=li["invoicedTotalInEuroGross"], sent_date=li["invoiceSentDate"][:10], invoice_type=li["invoiceType"], status=li["paymentStatus"])
    return out
