"""Compare a closed Slovenian calendar month with locally entered invoice lines."""

import csv
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from io import StringIO
import re
from zoneinfo import ZoneInfo

from .pricing import _money


INVOICE_KIND = "invoice_comparison"
FIELDS = {
    "import_kwh": "Imported energy",
    "export_kwh": "Exported energy",
    "supply_net": "Supply",
    "export_net": "Export credit",
    "subscription_net": "Subscription",
    "network_energy_net": "Network energy charge",
    "network_power_net": "Network power charge",
    "excess_power_net": "Excess power charge",
    "levies_net": "Levies",
    "excise_net": "Excise duty",
    "vat_import": "Import VAT",
    "vat_export": "Export VAT",
}
SUPPLY_FIELDS = {
    "supply_net": ("import_subtotal", "import_coverage", (
        "missing_contract", "missing_import_price", "incomplete_import_energy", "reference_import_price",
    )),
    "export_net": ("export_subtotal", "export_coverage", (
        "missing_contract", "missing_export_price", "incomplete_export_energy", "reference_export_price",
    )),
    "subscription_net": ("subscription_subtotal", "subscription_coverage", (
        "missing_contract", "missing_subscription", "reference_subscription",
    )),
}


def month_bounds(month):
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise ValueError("invalid_invoice_month")
    year, number = map(int, month.split("-"))
    if year < 1971 or year > 9998:
        raise ValueError("invalid_invoice_month")
    zone = ZoneInfo("Europe/Ljubljana")
    start = datetime(year, number, 1, tzinfo=zone)
    end = datetime(year + number // 12, number % 12 + 1, 1, tzinfo=zone)
    return int(start.timestamp()), int(end.timestamp())


def invoice_amounts(amounts):
    if not isinstance(amounts, dict) or set(amounts) - FIELDS.keys():
        raise ValueError("invalid_invoice_fields")
    result = {}
    for key, raw in amounts.items():
        amount = _money(raw.replace(",", ".") if isinstance(raw, str) else raw, key)
        if amount is None:
            continue
        energy = key.endswith("_kwh")
        precision = Decimal("0.001" if energy else "0.01")
        if (energy and amount < 0) or amount.quantize(precision) != amount:
            raise ValueError("invalid_invoice_amount")
        result[key] = str((Decimal(0) if amount == 0 else amount).quantize(precision))
    if not result:
        raise ValueError("empty_invoice")
    return result


def invoice_rows(view, amounts):
    """Keep useful subtotals visible, and subtract only comparable amounts."""
    scenario = view["comparison"]["results"][0]
    offer_id = scenario["scenario"]["identifier"]
    bill = view["regional_bills"].get(offer_id)
    intervals = view["intervals"]
    export_enabled = view["comparison"]["scope"] == "import_export"
    rows = []
    for key in FIELDS:
        coverage = None
        unit = "kWh" if key.endswith("_kwh") else "EUR"
        precision = Decimal("0.001" if unit == "kWh" else "0.01")
        if key in {"export_kwh", "export_net", "vat_export"} and not export_enabled:
            if key not in amounts:
                continue
            value, reasons = None, {"export_not_configured"}
        elif unit == "kWh":
            role = key.removesuffix("_kwh")
            measured = [Decimal(str(row["energy_kwh"][role])) for row in intervals if row["complete"][role]]
            coverage = len(measured) / len(intervals)
            value = sum(measured, Decimal(0)) if measured else None
            reasons = {f"incomplete_{role}_energy"} if coverage < 1 else set()
        elif key in SUPPLY_FIELDS:
            subtotal, coverage_key, relevant = SUPPLY_FIELDS[key]
            coverage = scenario[coverage_key]
            value = scenario[subtotal]
            reasons = {reason for row in scenario["intervals"] for reason in row["reasons"] if reason in relevant}
        else:
            value = bill["components"][key] if bill else None
            reasons = set(bill["component_reasons"].get(key, ())) if bill else {"regional_validity"}
        partial = any(not reason.startswith(("reference_", "unconfirmed_")) for reason in reasons)
        status = "unknown" if value is None else "partial" if partial else "reference" if reasons else "complete"
        estimate = None if value is None else Decimal(value).quantize(precision, rounding=ROUND_HALF_UP)
        entered = amounts.get(key)
        difference = Decimal(entered) - estimate if entered is not None and status in {"complete", "reference"} else None
        rows.append({
            "key": key, "unit": unit, "status": status, "coverage": coverage, "reasons": sorted(reasons),
            "estimate": None if estimate is None else str(estimate), "invoice": entered,
            "difference": None if difference is None else str(difference),
        })
    return rows


def render_invoice(data, format):
    headers = ("Item", "Unit", "Estimate", "Invoice", "Invoice minus estimate", "Status", "Coverage", "Details")
    attribution = "; ".join("Energy-Charts.info: " + str(source["license"]) for source in data["market_provenance"].values())
    rows = [
        (FIELDS[row["key"]], row["unit"], row["estimate"], row["invoice"], row["difference"], row["status"],
         row["coverage"], ", ".join(row["reasons"]))
        for row in data["rows"]
    ]
    if format == "csv":
        output = StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(("Month", "Profile version", *headers, "Market attribution"))
        writer.writerows((data["month"], data["profile_id"], *row, attribution) for row in rows)
        return output.getvalue()
    if format != "html":
        raise ValueError("unsupported_report_format")
    heading = "".join(f'<th scope="col">{escape(value)}</th>' for value in headers)
    body = "".join("<tr>" + "".join(
        f"<td>{escape(str(value)) if value is not None else ''}</td>" for value in row
    ) + "</tr>" for row in rows)
    return (
        '<!doctype html><meta charset="utf-8"><title>Electricity invoice comparison</title>'
        f'<h1>Electricity invoice comparison · {escape(data["month"])}</h1>'
        f'<p>Offer: {escape(data["offer_name"])} · Profile version: {escape(data["profile_id"])}</p>'
        '<p>EUR amounts exclude VAT except for the VAT lines. The comparison covers individual lines.</p>'
        f'<table><thead><tr>{heading}</tr></thead><tbody>{body}</tbody></table>'
        + (f'<p>{escape(attribution)}</p>' if attribution else "")
    )
