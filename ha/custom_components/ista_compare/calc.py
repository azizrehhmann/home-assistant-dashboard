"""Pure logic (no Home Assistant imports): one ista EcoTrend consumption unit -> heating vs average comparison."""
from __future__ import annotations


def _num(v):
    # ista sends strings with a German decimal comma ("189,5"); also accept numbers / None
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(".", "").replace(",", ".") if "," in str(v) else str(v))
    except ValueError:
        return None


def _r(v, n=1):
    return None if v is None else round(v, n)


def compute(raw) -> dict:
    months = {}
    for c in (raw or {}).get("consumptions") or []:
        d = (c or {}).get("date") or {}
        if not d.get("year") or not d.get("month"):
            continue
        for r in c.get("readings") or []:
            if (r or {}).get("type") == "heating":
                months[f"{int(d['year'])}-{int(d['month']):02d}"] = (
                    _num(r.get("additionalValue")),
                    _num((r.get("averageConsumption") or {}).get("additionalAverageConsumptionValue")),
                )
    keys = sorted(months)
    monthly = [{"month": k, "you_kwh": _r(months[k][0]), "avg_kwh": _r(months[k][1])} for k in keys[-13:]]
    both = [k for k in keys if months[k][0] is not None and months[k][1] is not None][-12:]
    you = sum(months[k][0] for k in both)
    avg = sum(months[k][1] for k in both)
    last = both[-1] if both else None
    return {
        "monthly": monthly,
        "you_12m": _r(you) if both else None,
        "avg_12m": _r(avg) if both else None,
        "pct_of_avg": round(100 * you / avg) if avg else None,
        "latest_month": last,
        "latest_you_kwh": _r(months[last][0]) if last else None,
        "latest_avg_kwh": _r(months[last][1]) if last else None,
    }
